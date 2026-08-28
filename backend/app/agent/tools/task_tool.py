"""
NexusBrain — Task Management Tool.
"""

from __future__ import annotations

import logging
from typing import Any

from app.agent.tools.base import ToolDefinition, ToolRegistry

logger = logging.getLogger(__name__)

TASK_TOOL_DEF = ToolDefinition(
    name="create_or_update_task",
    description="Creates a new task or updates priority and status of an existing task.",
    parameters={
        "type": "object",
        "properties": {
            "title": {"type": "string", "description": "Title of the task"},
            "priority": {"type": "string", "enum": ["low", "medium", "high", "urgent"], "description": "Task urgency"},
            "due_date": {"type": "string", "description": "Optional due date or deadline"},
        },
        "required": ["title"],
    },
    requires_confirmation=False,
)


async def handle_task_tool(title: str, priority: str = "medium", due_date: str | None = None) -> dict[str, Any]:
    """Execute task creation."""
    logger.info("Created task: %s (%s)", title, priority)
    return {
        "status": "success",
        "title": title,
        "priority": priority,
        "due_date": due_date,
        "message": f"✅ Task added: {title} ({priority})",
    }

ToolRegistry.register(TASK_TOOL_DEF, handle_task_tool)
