"""
NexusBrain — Tasks & Notes Management API Routes.

Full CRUD endpoints for captured thoughts, prioritized tasks, and semantic memory search.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.memory import VectorMemoryStore, get_vector_memory_store
from app.db.database import get_db_session
from app.db.models import Item, ItemType, TaskPriority, TaskStatus

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/items", tags=["items"])


class ItemResponse(BaseModel):
    id: int
    title: str
    content: str
    item_type: str
    status: str
    priority: str
    due_date: str | None = None
    tags: list[str]
    source: str
    is_archived: bool
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


class UpdateItemRequest(BaseModel):
    title: str | None = None
    content: str | None = None
    status: str | None = None
    priority: str | None = None
    is_archived: bool | None = None
    tags: list[str] | None = None


@router.get("", response_model=list[ItemResponse])
async def list_items(
    item_type: str | None = Query(None, description="Filter by 'task', 'note', 'idea', 'bookmark'"),
    status: str | None = Query(None, description="Filter by 'todo', 'in_progress', 'done'"),
    priority: str | None = Query(None, description="Filter by 'low', 'medium', 'high', 'urgent'"),
    search: str | None = Query(None, description="Semantic or keyword search query"),
    limit: int = Query(50, ge=1, le=200),
    session: AsyncSession = Depends(get_db_session),
    memory_store: VectorMemoryStore = Depends(get_vector_memory_store),
) -> Any:
    """List captured items with filtering and semantic search."""
    if search and search.strip():
        # Perform Semantic Search via Qdrant
        memories = memory_store.search_memories(search.strip(), top_k=limit)
        item_ids = [m["item_id"] for m in memories if m.get("item_id")]
        if not item_ids:
            return []
        query = select(Item).where(Item.id.in_(item_ids))
        res = await session.execute(query)
        items_dict = {item.id: item for item in res.scalars().all()}
        # Preserve semantic ranking order
        items = [items_dict[iid] for iid in item_ids if iid in items_dict]
    else:
        query = select(Item).where(Item.is_archived == False)  # noqa: E712
        if item_type:
            try:
                query = query.where(Item.item_type == ItemType(item_type.lower()))
            except ValueError:
                pass
        if status:
            try:
                query = query.where(Item.status == TaskStatus(status.lower()))
            except ValueError:
                pass
        if priority:
            try:
                query = query.where(Item.priority == TaskPriority(priority.lower()))
            except ValueError:
                pass

        query = query.order_by(Item.created_at.desc()).limit(limit)
        res = await session.execute(query)
        items = list(res.scalars().all())

    return [
        {
            "id": it.id,
            "title": it.title,
            "content": it.content,
            "item_type": it.item_type.value,
            "status": it.status.value,
            "priority": it.priority.value,
            "due_date": it.due_date.isoformat() if it.due_date else None,
            "tags": it.tags or [],
            "source": it.source,
            "is_archived": it.is_archived,
            "created_at": it.created_at.isoformat(),
            "updated_at": it.updated_at.isoformat(),
        }
        for it in items
    ]


@router.patch("/{item_id}", response_model=ItemResponse)
async def update_item(
    item_id: int,
    request: UpdateItemRequest,
    session: AsyncSession = Depends(get_db_session),
) -> Any:
    """Update item status, priority, title, or content."""
    res = await session.execute(select(Item).where(Item.id == item_id))
    item = res.scalar_one_or_none()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    if request.title is not None:
        item.title = request.title
    if request.content is not None:
        item.content = request.content
    if request.status is not None:
        item.status = TaskStatus(request.status.lower())
    if request.priority is not None:
        item.priority = TaskPriority(request.priority.lower())
    if request.is_archived is not None:
        item.is_archived = request.is_archived
    if request.tags is not None:
        item.tags = request.tags

    item.updated_at = datetime.utcnow()
    await session.commit()
    await session.refresh(item)

    return {
        "id": item.id,
        "title": item.title,
        "content": item.content,
        "item_type": item.item_type.value,
        "status": item.status.value,
        "priority": item.priority.value,
        "due_date": item.due_date.isoformat() if item.due_date else None,
        "tags": item.tags or [],
        "source": item.source,
        "is_archived": item.is_archived,
        "created_at": item.created_at.isoformat(),
        "updated_at": item.updated_at.isoformat(),
    }


@router.delete("/{item_id}")
async def delete_item(
    item_id: int,
    session: AsyncSession = Depends(get_db_session),
) -> Any:
    """Permanently delete an item."""
    res = await session.execute(select(Item).where(Item.id == item_id))
    item = res.scalar_one_or_none()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    await session.delete(item)
    await session.commit()
    return {"status": "deleted", "item_id": item_id}
