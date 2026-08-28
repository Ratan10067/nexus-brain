"""
NexusBrain — Quick Capture & Ingestion API Routes.

Omni-channel entry point for thoughts, tasks, links, and agent commands.
Routes through the fast Local SLM (<50ms) for zero-cost classification.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.memory import VectorMemoryStore, get_vector_memory_store
from app.core.slm_classifier import ClassificationResult, LocalSLMClassifier
from app.db.database import get_db_session
from app.db.models import Item, ItemType, TaskPriority, TaskStatus

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/capture", tags=["capture"])

_classifier = LocalSLMClassifier()


class CaptureRequest(BaseModel):
    raw_text: str = Field(..., description="Raw note, task, link, or command text")
    source: str = Field("web", description="Ingestion source: 'telegram', 'web', 'cli', 'api'")


class CaptureResponse(BaseModel):
    status: str
    intent: str
    title: str
    item_id: int | None = None
    item_type: str | None = None
    escalate_to_cloud: bool
    classification: ClassificationResult
    message: str


@router.post("", response_model=CaptureResponse)
async def capture_item(
    request: CaptureRequest,
    session: AsyncSession = Depends(get_db_session),
    memory_store: VectorMemoryStore = Depends(get_vector_memory_store),
) -> Any:
    """
    Ingest a raw thought, task, or action command.
    1. Classifies with Local SLM (<50ms).
    2. Saves structured item to database.
    3. Indexes into Qdrant semantic memory.
    4. Routes to Gemini Agent if action or complex search is required.
    """
    raw_text = request.raw_text.strip()
    if not raw_text:
        raise HTTPException(status_code=400, detail="Capture text cannot be empty")

    # 1. Local SLM Classification (<50ms)
    clf = await _classifier.classify(raw_text)

    # 2. Map intent to DB ItemType & Priority
    type_map = {
        "TASK": ItemType.TASK,
        "NOTE": ItemType.NOTE,
        "IDEA": ItemType.IDEA,
        "BOOKMARK": ItemType.BOOKMARK,
        "SEARCH": ItemType.NOTE,
        "ACTION": ItemType.TASK,
    }
    item_type = type_map.get(clf.intent, ItemType.NOTE)

    priority_map = {
        "urgent": TaskPriority.URGENT,
        "high": TaskPriority.HIGH,
        "medium": TaskPriority.MEDIUM,
        "low": TaskPriority.LOW,
    }
    task_priority = priority_map.get(clf.priority, TaskPriority.MEDIUM)

    # 3. Save to Database
    item = Item(
        title=clf.title,
        content=clf.cleaned_content,
        item_type=item_type,
        status=TaskStatus.TODO if item_type == ItemType.TASK else TaskStatus.DONE,
        priority=task_priority,
        tags=clf.tags,
        source=request.source,
    )
    session.add(item)
    await session.commit()
    await session.refresh(item)

    # 4. Save to Semantic Vector Memory
    try:
        point_id = memory_store.save_memory(
            text=f"{item.title}: {item.content}",
            metadata={
                "item_id": item.id,
                "item_type": item.item_type.value,
                "tags": item.tags,
                "created_at": item.created_at.isoformat(),
            },
        )
        item.qdrant_point_id = point_id
        await session.commit()
    except Exception as e:
        logger.warning("Vector memory indexing failed: %s", e)

    message_map = {
        "TASK": f"✅ Added task: {item.title}",
        "NOTE": f"💡 Saved note: {item.title}",
        "IDEA": f"🚀 Saved idea: {item.title}",
        "BOOKMARK": f"🔗 Saved bookmark: {item.title}",
        "SEARCH": f"🔍 Processing search query...",
        "ACTION": f"⚡ Escalating action command to Agent...",
    }

    return {
        "status": "success",
        "intent": clf.intent,
        "title": item.title,
        "item_id": item.id,
        "item_type": item.item_type.value,
        "escalate_to_cloud": clf.escalate_to_cloud,
        "classification": clf,
        "message": message_map.get(clf.intent, "Saved successfully"),
    }
