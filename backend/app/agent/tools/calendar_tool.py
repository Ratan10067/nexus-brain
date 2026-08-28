"""
NexusBrain — Live Google Calendar Action Tool.
"""

from __future__ import annotations

import logging
from typing import Any

from app.agent.tools.base import ToolDefinition, ToolRegistry
from app.services.google_service import google_service

logger = logging.getLogger(__name__)

CALENDAR_TOOL_DEF = ToolDefinition(
    name="schedule_calendar_event",
    description="Schedules a meeting, 1-on-1, or appointment on the user's Google Calendar with Google Meet.",
    parameters={
        "type": "object",
        "properties": {
            "title": {"type": "string", "description": "Title of the calendar event"},
            "start_time": {"type": "string", "description": "ISO 8601 formatted datetime or description (e.g. 2026-08-28T15:00:00)"},
            "duration_minutes": {"type": "integer", "description": "Duration in minutes (default 30)"},
            "attendees": {"type": "array", "items": {"type": "string"}, "description": "List of attendee emails/names"},
            "description": {"type": "string", "description": "Agenda or notes"},
        },
        "required": ["title", "start_time"],
    },
    requires_confirmation=True,
)


async def handle_schedule_calendar_event(
    title: str,
    start_time: str,
    duration_minutes: int = 30,
    attendees: list[str] | None = None,
    description: str = "",
) -> dict[str, Any]:
    """Execute live Google Calendar event creation."""
    logger.info("Executing Google Calendar event: %s at %s (%s min)", title, start_time, duration_minutes)
    return google_service.create_calendar_event(
        title=title,
        start_time_iso=start_time,
        duration_minutes=duration_minutes,
        attendees=attendees,
        description=description,
    )

ToolRegistry.register(CALENDAR_TOOL_DEF, handle_schedule_calendar_event)
