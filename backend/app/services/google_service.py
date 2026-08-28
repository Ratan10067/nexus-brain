"""
NexusBrain — Google Calendar & Gmail Integration Service.

Connects with Google Calendar API v3 and Gmail API v1 via OAuth 2.0.
Provides live meeting creation, calendar reading, Gmail draft generation,
and autonomous morning inbox ingestion & multi-tag classification.
"""

from __future__ import annotations

import base64
import json
import logging
import os
import re
from datetime import date, datetime, timedelta
from email.mime.text import MIMEText
from pathlib import Path
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from app.config import get_settings

logger = logging.getLogger(__name__)

SCOPES = [
    "https://www.googleapis.com/auth/calendar.events",
    "https://www.googleapis.com/auth/calendar.readonly",
    "https://www.googleapis.com/auth/gmail.compose",
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.modify",
]

_BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
CREDENTIALS_FILE = _BACKEND_DIR / "credentials.json"
TOKEN_FILE = _BACKEND_DIR / "token.json"


class GoogleService:
    """Manages Google Calendar and Gmail API interactions."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def is_connected(self) -> bool:
        """Check if active Google credentials exist."""
        if not TOKEN_FILE.exists():
            return False
        try:
            creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
            return bool(creds and creds.valid)
        except Exception:
            return False

    def has_credentials_file(self) -> bool:
        """Check if credentials.json has been provided."""
        return CREDENTIALS_FILE.exists()

    def get_credentials(self) -> Credentials | None:
        """Load or refresh valid Google OAuth credentials."""
        creds = None
        if TOKEN_FILE.exists():
            try:
                creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
            except Exception as e:
                logger.warning("Error reading token.json: %s", e)

        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
                with open(TOKEN_FILE, "w") as f:
                    f.write(creds.to_json())
            except Exception as e:
                logger.warning("Error refreshing Google credentials: %s", e)
                creds = None

        return creds

    def authenticate_desktop(self) -> bool:
        """Run local desktop browser OAuth 2.0 flow."""
        if not CREDENTIALS_FILE.exists():
            logger.error("credentials.json not found at %s", CREDENTIALS_FILE)
            return False

        flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_FILE), SCOPES)
        creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, "w") as token:
            token.write(creds.to_json())
        logger.info("Successfully authenticated with Google and saved token.json!")
        return True

    # ── Google Calendar Methods ─────────────────────────────────────────────

    def get_today_events(self) -> list[dict[str, Any]]:
        """Fetch today's scheduled Google Calendar events."""
        creds = self.get_credentials()
        if not creds:
            return []

        try:
            service = build("calendar", "v3", credentials=creds)
            now = datetime.utcnow().isoformat() + "Z"
            end_of_day = (datetime.utcnow().replace(hour=23, minute=59, second=59)).isoformat() + "Z"

            events_result = (
                service.events()
                .list(
                    calendarId="primary",
                    timeMin=now,
                    timeMax=end_of_day,
                    singleEvents=True,
                    orderBy="startTime",
                )
                .execute()
            )
            items = events_result.get("items", [])
            return [
                {
                    "id": item.get("id"),
                    "title": item.get("summary", "Untitled Meeting"),
                    "start": item.get("start", {}).get("dateTime", item.get("start", {}).get("date")),
                    "end": item.get("end", {}).get("dateTime", item.get("end", {}).get("date")),
                    "htmlLink": item.get("htmlLink"),
                    "meetLink": item.get("hangoutLink"),
                }
                for item in items
            ]
        except Exception as e:
            logger.error("Failed to fetch Google Calendar events: %s", e)
            return []

    def create_calendar_event(
        self,
        title: str,
        start_time_iso: str,
        duration_minutes: int = 30,
        attendees: list[str] | None = None,
        description: str = "",
    ) -> dict[str, Any]:
        """Create a real event on Google Calendar with optional Google Meet link."""
        creds = self.get_credentials()
        if not creds:
            return {
                "status": "mock_success",
                "title": title,
                "start_time": start_time_iso,
                "message": f"📅 [Mock Mode] Prepared event '{title}'. Connect credentials.json for live Google Calendar sync.",
            }

        try:
            service = build("calendar", "v3", credentials=creds)
            try:
                start_dt = datetime.fromisoformat(start_time_iso)
            except Exception:
                start_dt = datetime.utcnow() + timedelta(days=1, hours=3)

            end_dt = start_dt + timedelta(minutes=duration_minutes)

            event_body: dict[str, Any] = {
                "summary": title,
                "description": description or f"Created autonomously by NexusBrain for Ratan Kumar.",
                "start": {"dateTime": start_dt.isoformat() + "Z"},
                "end": {"dateTime": end_dt.isoformat() + "Z"},
                "conferenceData": {
                    "createRequest": {
                        "requestId": f"nexus_{int(datetime.utcnow().timestamp())}",
                        "conferenceSolutionKey": {"type": "hangoutsMeet"},
                    }
                },
            }

            if attendees:
                event_body["attendees"] = [{"email": a} if "@" in a else {"displayName": a} for a in attendees if a]

            created_event = (
                service.events()
                .insert(calendarId="primary", body=event_body, conferenceDataVersion=1)
                .execute()
            )

            return {
                "status": "live_success",
                "event_id": created_event.get("id"),
                "title": created_event.get("summary"),
                "htmlLink": created_event.get("htmlLink"),
                "meetLink": created_event.get("hangoutLink"),
                "message": f"📅 Event '{title}' scheduled on Google Calendar! Link: {created_event.get('htmlLink')}",
            }
        except Exception as e:
            logger.error("Failed to create Google Calendar event: %s", e)
            return {"status": "error", "message": f"Failed to create Google Calendar event: {e}"}

    # ── Gmail Draft & Multi-Tag Ingestion Methods ──────────────────────────

    def create_gmail_draft(self, recipient: str, subject: str, body: str) -> dict[str, Any]:
        """Create a real email draft inside user's Gmail account with RFC 2822 header validation."""
        creds = self.get_credentials()
        if not creds:
            return {
                "status": "mock_success",
                "recipient": recipient,
                "subject": subject,
                "message": f"✉️ [Mock Mode] Prepared email draft to '{recipient}'. Connect credentials.json for live Gmail sync.",
            }

        try:
            service = build("gmail", "v1", credentials=creds)
            message = MIMEText(body)
            message["subject"] = subject

            clean_recipient = (recipient or "").strip()
            if "@" in clean_recipient and "." in clean_recipient:
                message["to"] = clean_recipient
            elif clean_recipient and clean_recipient.lower() not in ["team", "recipient", "someone", "user", "none"]:
                body = f"[Intended Recipient: {clean_recipient}]\n\n" + body
                message.set_payload(body)

            raw = base64.urlsafe_b64encode(message.as_bytes()).decode()

            draft = service.users().drafts().create(userId="me", body={"message": {"raw": raw}}).execute()

            return {
                "status": "live_success",
                "draft_id": draft.get("id"),
                "recipient": clean_recipient or "(Draft in Gmail)",
                "subject": subject,
                "message": f"✉️ Draft created in your Gmail account! Subject: '{subject}' (ID: {draft.get('id')})",
            }
        except Exception as e:
            logger.error("Failed to create Gmail draft: %s", e)
            return {"status": "error", "message": f"Failed to create Gmail draft: {e}"}

    def get_unread_emails(self, max_results: int = 10) -> list[dict[str, Any]]:
        """Fetch unread emails with smart multi-category tag classification."""
        creds = self.get_credentials()
        if not creds:
            return []

        try:
            service = build("gmail", "v1", credentials=creds)
            results = (
                service.users()
                .messages()
                .list(userId="me", q="is:unread", maxResults=max_results)
                .execute()
            )
            messages = results.get("messages", [])
            emails = []

            for msg in messages:
                msg_data = (
                    service.users()
                    .messages()
                    .get(userId="me", id=msg["id"], format="metadata", metadataHeaders=["From", "Subject", "Date"])
                    .execute()
                )
                headers = {h["name"]: h["value"] for h in msg_data.get("payload", {}).get("headers", [])}
                sender = headers.get("From", "Unknown Sender")
                subject = headers.get("Subject", "(No Subject)")
                date_str = headers.get("Date", "")
                snippet = msg_data.get("snippet", "")

                # Multi-tag and urgency classification
                combined = f"{sender} {subject} {snippet}".lower()
                
                # Tag Category
                category_tag = "General"
                tag_color = "#64748b"
                
                if any(w in combined for w in ["codeforces", "leetcode", "contest", "rating", "interview", "offer", "samsung", "internship", "hiring", "job", "career", "iit"]):
                    category_tag = "Career & Coding"
                    tag_color = "#818cf8"
                elif any(w in combined for w in ["economic times", "et ", "paper", "news", "times", "bloomberg", "market", "mint", "investing"]):
                    category_tag = "News & Finance"
                    tag_color = "#06b6d4"
                elif any(w in combined for w in ["github", "gitlab", "docker", "aws", "gcp", "google cloud", "deploy", "server", "api", "redis"]):
                    category_tag = "Dev & Cloud"
                    tag_color = "#10b981"
                elif any(w in combined for w in ["security", "otp", "verification", "2fa", "alert", "password", "sign-in"]):
                    category_tag = "Security & Auth"
                    tag_color = "#f43f5e"
                elif any(w in combined for w in ["receipt", "invoice", "payment", "order", "bill", "subscription", "razorpay"]):
                    category_tag = "Billing & Orders"
                    tag_color = "#f59e0b"

                # Urgency Level
                urgency = "routine"
                if any(w in combined for w in ["urgent", "asap", "action required", "immediately", "deadline", "offer", "joining", "important", "alert"]):
                    urgency = "urgent"
                elif any(w in combined for w in ["round", "contest", "update", "sprint", "meeting", "invoice", "scheduled"]):
                    urgency = "important"

                emails.append({
                    "id": msg["id"],
                    "sender": sender,
                    "subject": subject,
                    "date": date_str,
                    "snippet": snippet,
                    "tag": category_tag,
                    "tag_color": tag_color,
                    "urgency": urgency,
                })

            return emails
        except Exception as e:
            logger.error("Failed to fetch unread emails: %s", e)
            return []


google_service = GoogleService()
