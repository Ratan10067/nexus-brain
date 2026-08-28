"""
NexusBrain — Live Gmail Draft Action Tool.
"""

from __future__ import annotations

import logging
from typing import Any

from app.agent.tools.base import ToolDefinition, ToolRegistry
from app.services.google_service import google_service

logger = logging.getLogger(__name__)

EMAIL_TOOL_DEF = ToolDefinition(
    name="draft_email",
    description="Drafts a professional email reply or message directly in the user's Gmail account.",
    parameters={
        "type": "object",
        "properties": {
            "recipient": {"type": "string", "description": "Recipient email or name"},
            "subject": {"type": "string", "description": "Subject line"},
            "body": {"type": "string", "description": "Email body content"},
        },
        "required": ["recipient", "subject", "body"],
    },
    requires_confirmation=True,
)


async def handle_draft_email(recipient: str, subject: str, body: str) -> dict[str, Any]:
    """Execute live Gmail draft creation."""
    logger.info("Executing Gmail draft to %s: %s", recipient, subject)
    return google_service.create_gmail_draft(
        recipient=recipient,
        subject=subject,
        body=body,
    )

ToolRegistry.register(EMAIL_TOOL_DEF, handle_draft_email)
