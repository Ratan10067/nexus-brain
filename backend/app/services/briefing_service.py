"""
NexusBrain — Morning Executive Briefing Service.

Aggregates upcoming calendar commitments, pending high-priority tasks,
unprocessed emails from Gmail, and recent ideas into a prioritized,
actionable morning executive plan.
"""

from __future__ import annotations

import logging
from datetime import date, datetime
from typing import Any

import google.generativeai as genai
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db.models import DailyBriefing, Item, ItemType, TaskPriority, TaskStatus
from app.services.google_service import google_service

logger = logging.getLogger(__name__)


BRIEFING_PROMPT_TEMPLATE = """You are NexusBrain, an elite AI Chief-of-Staff compiling the Official Daily Morning Executive Briefing for today ({today_date}).

Context & Live Inputs for Today:
1. Google Calendar Events ({cal_count} meetings scheduled):
{cal_text}

2. Unread Gmail Ingestion & Triage ({email_count} emails):
{email_text}

3. Pending Tasks ({task_count} items):
{tasks_text}

4. Recent Ideas & Notes Captured ({notes_count} items):
{notes_text}

Generate a concise, highly motivating, and structured Executive Briefing in standard Markdown using EXACTLY this format:

# ☀️ Morning Executive Brief — {today_date}

## 📅 Today's Live Schedule & Meetings
(Bulleted list of today's Google Calendar meetings with times and Google Meet links)

## 📬 Morning Email Intelligence & Triage
(List unread emails categorized by [URGENT], [IMPORTANT], [ROUTINE] with 1-line summary)

## 🎯 Top 3 High-Impact Priorities for Today
(List the 3 most critical items to conquer first with clear outcomes)

## ⚡ Task Action Plan & Deadlines
(Bulleted list of pending tasks categorized by priority)

## 💡 Creative Sparks & Recent Ideas
(Highlight 1-2 key ideas or learning notes captured recently to keep in mind)

## 🚀 Chief-of-Staff Daily Quote & Focus
(A sharp, punchy 1-sentence thought to set high velocity for the day)
"""


class BriefingService:
    """Generates daily morning briefings."""

    def __init__(self) -> None:
        self.settings = get_settings()

    async def generate_daily_briefing(self, session: AsyncSession) -> dict[str, Any]:
        """Synthesize today's executive briefing."""
        today_str = date.today().isoformat()

        # 1. Fetch live Google Calendar events
        cal_events = google_service.get_today_events() if google_service.is_connected() else []
        cal_text = (
            "\n".join([f"- 🕒 {e['title']} ({e.get('start', 'TBD')}) [Meet: {e.get('meetLink', 'None')}]" for e in cal_events])
            if cal_events
            else "No Google Calendar meetings scheduled for today."
        )

        # 2. Fetch unread Gmail messages
        unread_emails = google_service.get_unread_emails(max_results=6) if google_service.is_connected() else []
        email_text = (
            "\n".join([f"- [{e['urgency'].upper()}] From: {e['sender']} | Subject: {e['subject']} — \"{e['snippet'][:80]}...\"" for e in unread_emails])
            if unread_emails
            else "Inbox zero: No unread emails."
        )

        # 3. Fetch pending tasks
        task_query = (
            select(Item)
            .where(Item.item_type == ItemType.TASK, Item.status != TaskStatus.DONE, Item.is_archived == False)
            .order_by(Item.priority.desc(), Item.created_at.desc())
            .limit(15)
        )
        task_res = await session.execute(task_query)
        tasks = list(task_res.scalars().all())

        # 4. Fetch recent ideas & notes
        notes_query = (
            select(Item)
            .where(Item.item_type.in_([ItemType.IDEA, ItemType.NOTE]), Item.is_archived == False)
            .order_by(Item.created_at.desc())
            .limit(10)
        )
        notes_res = await session.execute(notes_query)
        notes = list(notes_res.scalars().all())

        tasks_text = "\n".join([f"- [{t.priority.value.upper()}] {t.title}: {t.content}" for t in tasks]) or "No pending tasks."
        notes_text = "\n".join([f"- [{n.item_type.value.upper()}] {n.title}: {n.content}" for n in notes]) or "No recent notes."

        prompt = BRIEFING_PROMPT_TEMPLATE.format(
            today_date=today_str,
            cal_count=len(cal_events),
            cal_text=cal_text,
            email_count=len(unread_emails),
            email_text=email_text,
            task_count=len(tasks),
            tasks_text=tasks_text,
            notes_count=len(notes),
            notes_text=notes_text,
        )

        markdown_content = ""
        summary_line = f"Morning plan for {today_str} ({len(cal_events)} meetings, {len(unread_emails)} unread emails, {len(tasks)} pending tasks)"

        has_valid_key = bool(self.settings.gemini_api_key and not self.settings.gemini_api_key.startswith("your_"))
        if has_valid_key:
            try:
                genai.configure(api_key=self.settings.gemini_api_key)
                model = genai.GenerativeModel(
                    model_name=self.settings.gemini_model,
                )
                res = await model.generate_content_async(prompt)
                markdown_content = res.text or ""
            except Exception as e:
                logger.warning("Gemini briefing generation failed (%s), using template fallback", e)

        if not markdown_content:
            urgent_tasks = [t for t in tasks if t.priority in [TaskPriority.URGENT, TaskPriority.HIGH]]
            top_3_text = "\n".join([f"1. **{t.title}** ({t.priority.value.upper()})" for t in urgent_tasks[:3]]) or "1. Review sprint roadmap\n2. Execute high-priority backend tasks\n3. Clear code reviews"
            
            markdown_content = f"""# ☀️ Morning Executive Brief — {today_str}

## 📅 Today's Live Schedule & Meetings
{cal_text}

## 📬 Morning Email Intelligence & Triage
{email_text}

## 🎯 Top 3 High-Impact Priorities for Today
{top_3_text}

## ⚡ Task Action Plan & Deadlines
{tasks_text}

## 💡 Creative Sparks & Recent Ideas
{notes_text}

## 🚀 Chief-of-Staff Daily Quote & Focus
> *"High agency and disciplined execution compound faster than raw effort."* — Focus on deep work blocks today.
"""

        # 5. Store in database
        briefing_query = select(DailyBriefing).where(DailyBriefing.briefing_date == today_str)
        b_res = await session.execute(briefing_query)
        briefing = b_res.scalar_one_or_none()

        if not briefing:
            briefing = DailyBriefing(
                briefing_date=today_str,
                summary=summary_line,
                markdown_content=markdown_content,
                high_priority_tasks_count=len([t for t in tasks if t.priority in [TaskPriority.URGENT, TaskPriority.HIGH]]),
            )
            session.add(briefing)
        else:
            briefing.markdown_content = markdown_content
            briefing.summary = summary_line

        await session.commit()
        await session.refresh(briefing)

        return {
            "id": briefing.id,
            "briefing_date": briefing.briefing_date,
            "summary": briefing.summary,
            "markdown_content": briefing.markdown_content,
            "high_priority_tasks_count": briefing.high_priority_tasks_count,
            "meetings_count": len(cal_events),
            "unread_emails_count": len(unread_emails),
            "tasks_analyzed": len(tasks),
            "notes_analyzed": len(notes),
            "generated_at": datetime.utcnow().isoformat(),
        }
