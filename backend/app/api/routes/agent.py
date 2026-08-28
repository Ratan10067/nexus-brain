"""
NexusBrain — Agent Chat, Tool Execution & Briefing API Routes.
"""

from __future__ import annotations

import logging
from datetime import date, datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.graph import agent_graph
from app.agent.tools import ToolRegistry
from app.db.database import get_db_session
from app.db.models import ActionLog, ActionStatus, DailyBriefing
from app.services.briefing_service import BriefingService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/agent", tags=["agent"])
_briefing_service = BriefingService()


class AgentChatRequest(BaseModel):
    message: str = Field(..., description="User message or command")


class AgentChatResponse(BaseModel):
    response: str
    proposed_actions: list[dict[str, Any]]
    requires_confirmation: bool
    context_memories: list[dict[str, Any]]


class ActionConfirmRequest(BaseModel):
    action_type: str
    payload: dict[str, Any]


@router.post("/chat", response_model=AgentChatResponse)
async def chat_with_agent(
    request: AgentChatRequest,
    session: AsyncSession = Depends(get_db_session),
) -> Any:
    """Execute LangGraph agent reasoning cycle with semantic memory recall."""
    user_msg = request.message.strip()
    if not user_msg:
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    # Run through LangGraph agent graph
    state_input = {
        "user_input": user_msg,
        "intent": "CHAT",
        "messages": [],
        "context_memories": [],
        "proposed_actions": [],
        "requires_confirmation": False,
        "final_response": "",
        "metadata": {},
    }

    result = await agent_graph.ainvoke(state_input)

    # If action proposed, log into ActionLog
    proposed_actions = result.get("proposed_actions", [])
    for pa in proposed_actions:
        action_log = ActionLog(
            action_type=pa.get("name", "unknown"),
            description=f"Action: {pa.get('name')}",
            payload=pa.get("arguments", {}),
            status=ActionStatus.PENDING_CONFIRMATION,
        )
        session.add(action_log)
    if proposed_actions:
        await session.commit()

    return {
        "response": result.get("final_response", "Processed request."),
        "proposed_actions": proposed_actions,
        "requires_confirmation": result.get("requires_confirmation", False),
        "context_memories": result.get("context_memories", []),
    }


@router.post("/actions/execute")
async def execute_action(
    request: ActionConfirmRequest,
    session: AsyncSession = Depends(get_db_session),
) -> Any:
    """Human-in-the-Loop: Execute confirmed tool action."""
    handler = ToolRegistry.get_handler(request.action_type)
    if not handler:
        raise HTTPException(status_code=404, detail=f"Tool '{request.action_type}' not found")

    try:
        result = await handler(**request.payload)
        
        # Log execution
        action_log = ActionLog(
            action_type=request.action_type,
            description=f"Executed: {request.action_type}",
            payload=request.payload,
            status=ActionStatus.EXECUTED,
            result=result,
            executed_at=datetime.utcnow(),
        )
        session.add(action_log)
        await session.commit()

        return {"status": "success", "result": result}
    except Exception as e:
        logger.error("Action execution failed: %s", e)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/briefing/today")
async def get_today_briefing(
    session: AsyncSession = Depends(get_db_session),
) -> Any:
    """Get today's executive briefing if generated, or generate fresh."""
    today_str = date.today().isoformat()
    q = select(DailyBriefing).where(DailyBriefing.briefing_date == today_str)
    res = await session.execute(q)
    briefing = res.scalar_one_or_none()

    if not briefing:
        return await _briefing_service.generate_daily_briefing(session)

    return {
        "id": briefing.id,
        "briefing_date": briefing.briefing_date,
        "summary": briefing.summary,
        "markdown_content": briefing.markdown_content,
        "high_priority_tasks_count": briefing.high_priority_tasks_count,
        "generated_at": briefing.created_at.isoformat(),
    }


@router.post("/briefing/generate")
async def generate_briefing(
    session: AsyncSession = Depends(get_db_session),
) -> Any:
    """Force generate a fresh Daily Morning Briefing."""
    return await _briefing_service.generate_daily_briefing(session)
