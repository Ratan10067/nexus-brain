"""
NexusBrain — LangGraph Multi-Node Agent Execution Graph.

Orchestrates semantic memory retrieval, Gemini 2.0 reasoning,
tool calling, and human-in-the-loop safety confirmation.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any

import google.generativeai as genai
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.graph import END, StateGraph

from app.agent.state import AgentState
from app.agent.tools.base import ToolRegistry
from app.config import get_settings
from app.core.memory import get_vector_memory_store

logger = logging.getLogger(__name__)


# ── System Prompts ─────────────────────────────────────────────────────────

AGENT_SYSTEM_PROMPT = """You are NexusBrain, an elite AI Executive Assistant and Personal Chief-of-Staff.
You sit across the user's notes, tasks, ideas, and calendar to execute actions, retrieve memories, and synthesize plans.

Capabilities:
1. When asked to schedule meetings/appointments, call `schedule_calendar_event`.
2. When asked to draft emails or messages, call `draft_email`.
3. When asked to create/manage tasks, call `create_or_update_task`.
4. When asked questions about the user's past notes or knowledge, synthesize an accurate answer citing retrieved context.

Rules:
- Be concise, direct, and proactive.
- Never invent past notes or meetings that are not in the context.
- If proposing an external action (calendar, email), formulate complete parameters clearly.

If you need to invoke a tool, output a JSON block formatted exactly as:
```json
{
  "tool_call": {
    "name": "tool_name",
    "arguments": { ... }
  },
  "explanation": "Brief explanation to user"
}
```
Otherwise, output clean standard Markdown responding directly to the user."""


# ── Graph Nodes ────────────────────────────────────────────────────────────

async def retrieve_context_node(state: AgentState) -> dict[str, Any]:
    """Node 1: Retrieve relevant notes and memories from Qdrant vector store."""
    user_input = state["user_input"]
    memory_store = get_vector_memory_store()
    
    memories = memory_store.search_memories(user_input, top_k=4, min_score=0.25)
    return {"context_memories": memories}


async def gemini_reasoning_node(state: AgentState) -> dict[str, Any]:
    """Node 2: Frontier Cloud Reasoning using Gemini 2.0 Flash / Pro."""
    settings = get_settings()
    user_input = state["user_input"]
    memories = state.get("context_memories", [])
    
    # Format memory context
    memory_context = ""
    if memories:
        memory_lines = [f"- [{m['item_type'].upper()}] {m['text']} (Score: {m['score']})" for m in memories]
        memory_context = "\n### Retrieved Relevant Context:\n" + "\n".join(memory_lines)

    # Format available tools
    tools = ToolRegistry.get_all_tools()
    tools_doc = "\n### Available Tools:\n" + "\n".join(
        [f"- `{t.name}`: {t.description} (Parameters: {json.dumps(t.parameters)})" for t in tools]
    )

    full_prompt = f"""Current Date & Time: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}
{memory_context}
{tools_doc}

User Request: {user_input}
"""

    proposed_actions = []
    requires_confirmation = False
    final_response = ""

    # Call Gemini API if valid key is present
    has_valid_key = bool(settings.gemini_api_key and not settings.gemini_api_key.startswith("your_"))
    
    if has_valid_key:
        try:
            genai.configure(api_key=settings.gemini_api_key)
            model = genai.GenerativeModel(
                model_name=settings.gemini_model,
                system_instruction=AGENT_SYSTEM_PROMPT,
            )
            response = await model.generate_content_async(full_prompt)
            raw_text = response.text or ""
            
            # Check for JSON tool call block
            if "```json" in raw_text:
                try:
                    json_str = raw_text.split("```json")[1].split("```")[0].strip()
                    parsed = json.loads(json_str)
                    if "tool_call" in parsed:
                        tc = parsed["tool_call"]
                        proposed_actions.append(tc)
                        requires_confirmation = True
                        final_response = parsed.get("explanation", f"Proposed action: {tc.get('name')}")
                except Exception:
                    final_response = raw_text
            else:
                final_response = raw_text
        except Exception as e:
            logger.warning("Gemini API call failed (%s), using local agent engine", e)

    if not final_response:
        # High-intelligence local mock planner when running offline / local
        lower = user_input.lower()
        if any(k in lower for k in ["schedule", "meet", "calendar", "call"]):
            title_clean = user_input.replace("schedule", "").replace("Schedule", "").strip().title()
            proposed_actions.append({
                "name": "schedule_calendar_event",
                "arguments": {
                    "title": title_clean or "Calendar Meeting",
                    "start_time": "Tomorrow at 3:00 PM",
                    "duration_minutes": 30,
                    "description": user_input,
                }
            })
            requires_confirmation = True
            final_response = f"📅 I have prepared the calendar invitation for **{title_clean}**. Please review and confirm to book."
        elif any(k in lower for k in ["email", "draft", "message"]):
            proposed_actions.append({
                "name": "draft_email",
                "arguments": {
                    "recipient": "Team / Recipient",
                    "subject": "Follow up on discussion",
                    "body": f"Hi,\n\nRegarding our discussion: {user_input}\n\nBest,\nRatan",
                }
            })
            requires_confirmation = True
            final_response = f"✉️ I have drafted the email. Please review the details before sending."
        elif memories:
            final_response = f"Based on your notes:\n\n" + "\n".join([f"• **{m['text']}**" for m in memories])
        else:
            final_response = f"Processed your request: '{user_input}'."

    return {
        "proposed_actions": proposed_actions,
        "requires_confirmation": requires_confirmation,
        "final_response": final_response,
        "messages": [AIMessage(content=final_response)],
    }


# ── Build Graph ────────────────────────────────────────────────────────────

def create_agent_graph() -> Any:
    """Build and compile the LangGraph StateGraph agent."""
    builder = StateGraph(AgentState)
    
    builder.add_node("retrieve_context", retrieve_context_node)
    builder.add_node("gemini_reasoning", gemini_reasoning_node)
    
    builder.set_entry_point("retrieve_context")
    builder.add_edge("retrieve_context", "gemini_reasoning")
    builder.add_edge("gemini_reasoning", END)
    
    return builder.compile()


# Compiled Singleton Graph
agent_graph = create_agent_graph()
