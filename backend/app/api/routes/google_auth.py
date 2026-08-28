"""
NexusBrain — Google OAuth Authentication & Email Routes.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services.google_service import google_service

router = APIRouter(prefix="/api/google", tags=["google"])


class GoogleStatusResponse(BaseModel):
    connected: bool
    has_credentials_file: bool
    today_events_count: int
    unread_emails_count: int


@router.get("/status", response_model=GoogleStatusResponse)
async def get_google_status() -> Any:
    """Check if Google Calendar & Gmail APIs are connected."""
    connected = google_service.is_connected()
    events = google_service.get_today_events() if connected else []
    emails = google_service.get_unread_emails(max_results=5) if connected else []
    return {
        "connected": connected,
        "has_credentials_file": google_service.has_credentials_file(),
        "today_events_count": len(events),
        "unread_emails_count": len(emails),
    }


@router.get("/emails")
async def get_unread_emails() -> Any:
    """Fetch unread emails with smart triage categorization."""
    if not google_service.is_connected():
        raise HTTPException(status_code=400, detail="Google account not connected")
    return google_service.get_unread_emails(max_results=10)


@router.post("/authenticate")
async def trigger_authentication() -> Any:
    """Trigger desktop browser Google OAuth flow."""
    if not google_service.has_credentials_file():
        raise HTTPException(
            status_code=400,
            detail="credentials.json not found in backend/ directory. Please add your credentials.json file first.",
        )
    success = google_service.authenticate_desktop()
    if not success:
        raise HTTPException(status_code=500, detail="Authentication failed")
    return {"status": "success", "message": "Successfully authenticated with Google Calendar & Gmail!"}
