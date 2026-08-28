"""
NexusBrain — Local SLM Intent Classifier & Fast Ingestion Router.

Leverages a lightweight local model (Ollama 2-4B SLM) for sub-50ms intent classification,
entity extraction, and routing decisions with zero cloud API cost.
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any

import httpx
from pydantic import BaseModel, Field

from app.config import get_settings

logger = logging.getLogger(__name__)


class ClassificationResult(BaseModel):
    """Structured result returned by the Local SLM router."""

    intent: str = Field(
        ...,
        description="Classified intent: 'NOTE', 'TASK', 'SEARCH', 'ACTION', 'BOOKMARK'",
    )
    title: str = Field(..., description="Concise 3-7 word title")
    cleaned_content: str = Field(..., description="Cleaned content text")
    priority: str = Field("medium", description="'low', 'medium', 'high', 'urgent'")
    due_date_hint: str | None = Field(None, description="Extracted relative or absolute time hint")
    tags: list[str] = Field(default_factory=list, description="Extracted category tags")
    escalate_to_cloud: bool = Field(
        False,
        description="True if request requires Gemini multi-step reasoning or tool execution",
    )
    confidence: float = Field(0.9, description="Confidence score 0.0-1.0")


SLM_SYSTEM_PROMPT = """You are NexusBrain's ultra-fast local intent classifier.
Analyze the user's raw message and categorize it into exactly ONE of the following:
- TASK: An action item or todo (e.g., "buy milk", "fix cache bug by Friday", "call doctor tomorrow").
- NOTE: A passive thought, meeting snippet, learning, or reflection.
- IDEA: A creative concept, feature pitch, or hypothesis.
- BOOKMARK: A URL, article link, or resource to read later.
- SEARCH: A question asking to retrieve past information (e.g. "what were my thoughts on redis?", "find my notes on gym").
- ACTION: A command requesting agent tool execution (e.g. "schedule a meeting with Rohan tomorrow at 3pm", "draft an email to manager").

Output MUST be strictly valid JSON matching this schema:
{
  "intent": "TASK" | "NOTE" | "IDEA" | "BOOKMARK" | "SEARCH" | "ACTION",
  "title": "Short descriptive title (3-7 words)",
  "cleaned_content": "Cleaned message body",
  "priority": "low" | "medium" | "high" | "urgent",
  "due_date_hint": "extracted date hint or null",
  "tags": ["tag1", "tag2"],
  "escalate_to_cloud": true_if_ACTION_or_complex_SEARCH_otherwise_false
}"""


class LocalSLMClassifier:
    """Fast local classifier powered by local Ollama SLM."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.base_url = self.settings.ollama_base_url
        self.model = self.settings.ollama_model

    async def classify(self, text: str) -> ClassificationResult:
        """
        Classify raw input text in real-time.
        Falls back to instant heuristic rule-engine if Ollama is unreachable.
        """
        text_clean = text.strip()
        if not text_clean:
            return ClassificationResult(
                intent="NOTE",
                title="Empty Note",
                cleaned_content="",
                priority="low",
                escalate_to_cloud=False,
            )

        try:
            timeout = httpx.Timeout(0.8, connect=0.3)
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(
                    f"{self.base_url}/api/generate",
                    json={
                        "model": self.model,
                        "prompt": f"{SLM_SYSTEM_PROMPT}\n\nUser input: \"{text_clean}\"\n\nJSON Response:",
                        "stream": False,
                        "format": "json",
                        "options": {
                            "temperature": 0.1,
                            "num_predict": 256,
                        },
                    },
                )
                if response.status_code == 200:
                    data = response.json()
                    raw_content = data.get("response", "{}")
                    parsed = json.loads(raw_content)

                    intent = parsed.get("intent", "NOTE").upper()
                    if intent not in {"TASK", "NOTE", "IDEA", "BOOKMARK", "SEARCH", "ACTION"}:
                        intent = "NOTE"

                    return ClassificationResult(
                        intent=intent,
                        title=parsed.get("title") or text_clean[:40],
                        cleaned_content=parsed.get("cleaned_content") or text_clean,
                        priority=parsed.get("priority", "medium").lower(),
                        due_date_hint=parsed.get("due_date_hint"),
                        tags=parsed.get("tags", []),
                        escalate_to_cloud=parsed.get("escalate_to_cloud", intent in {"ACTION", "SEARCH"}),
                        confidence=0.95,
                    )
        except Exception:
            pass

        # Fallback Heuristic Classifier (Zero Downtime, <1ms)
        return self._heuristic_fallback(text_clean)

    def _heuristic_fallback(self, text: str) -> ClassificationResult:
        """Rule-based instant fallback heuristic engine (<1ms)."""
        lower = text.lower()

        # URLs -> BOOKMARK
        if re.search(r"https?://", text):
            return ClassificationResult(
                intent="BOOKMARK",
                title=text[:40],
                cleaned_content=text,
                tags=["link", "web"],
                escalate_to_cloud=False,
            )

        # Action commands -> ACTION
        if any(lower.startswith(k) for k in ["schedule", "book", "send email", "draft email", "set meeting", "remind me to"]):
            return ClassificationResult(
                intent="ACTION",
                title=text[:35],
                cleaned_content=text,
                escalate_to_cloud=True,
                priority="high",
            )

        # Search queries -> SEARCH
        if any(lower.startswith(k) for k in ["what was", "find", "search", "where did i", "what did i write", "show me"]):
            return ClassificationResult(
                intent="SEARCH",
                title=text[:35],
                cleaned_content=text,
                escalate_to_cloud=True,
            )

        # Ideas -> IDEA
        if lower.startswith("idea:") or lower.startswith("idea "):
            clean = text.split(":", 1)[-1].strip() if ":" in text else text
            return ClassificationResult(
                intent="IDEA",
                title=clean[:40],
                cleaned_content=text,
                priority="medium",
                tags=["idea", "innovation"],
                escalate_to_cloud=False,
            )

        # Tasks / Todos -> TASK
        task_indicators = ["todo:", "task:", "remember to", "need to", "must", "buy", "fix", "call", "deploy"]
        if any(k in lower for k in task_indicators):
            priority = "urgent" if any(u in lower for u in ["urgent", "asap", "critical"]) else "medium"
            clean = text.split(":", 1)[-1].strip() if ":" in text else text
            return ClassificationResult(
                intent="TASK",
                title=clean[:40],
                cleaned_content=text,
                priority=priority,
                escalate_to_cloud=False,
                tags=["todo"],
            )

        # Default -> NOTE
        return ClassificationResult(
            intent="NOTE",
            title=text[:40] if len(text) > 40 else text,
            cleaned_content=text,
            priority="medium",
            escalate_to_cloud=False,
            tags=["general"],
        )
