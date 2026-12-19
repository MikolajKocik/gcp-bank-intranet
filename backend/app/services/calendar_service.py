"""Google Calendar API integration service."""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta
from typing import Any

from googleapiclient.discovery import build

from app.core.config import Settings
from app.core.google_auth import load_credentials
from app.models.schemas import CalendarMeeting

logger = logging.getLogger(__name__)


class CalendarService:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        
    
    def __str__(self) -> str:
        return "Google Calendar service, gets a events from the calendar"


    def list_upcoming_events(self, max_results: int = 10) -> list[CalendarMeeting]:
        creds = load_credentials(self._settings)
        if creds is None:
            raise PermissionError("Not authenticated. Visit /auth/login first.")

        service = build("calendar", "v3", credentials=creds)
        result = (
            service.events()
            .list(
                calendarId="primary",
                timeMin=datetime.now(UTC).isoformat(),
                timeMax=(datetime.now(UTC) + timedelta(days=30)).isoformat(),
                maxResults=max_results,
                singleEvents=True,
                eventTypes=["default"],
                orderBy="startTime",
            )
            .execute()
        )
        items: list[dict[str, Any]] = result.get("items", [])
        return [self._to_meeting(item) for item in items]

    @staticmethod
    def _to_meeting(item: dict[str, Any]) -> CalendarMeeting:
        start_raw = item.get("start", {}).get("dateTime") or item.get("start", {}).get("date", "")
        end_raw = item.get("end", {}).get("dateTime") or item.get("end", {}).get("date", "")

        start_time, date_label = CalendarService._format_start(start_raw)
        end_time = CalendarService._format_time(end_raw) if "T" in end_raw else ""

        organizer_data = item.get("organizer", {})
        organizer = organizer_data.get("displayName") or organizer_data.get("email", "")
        attendees = [
            attendee["email"]
            for attendee in item.get("attendees", [])
            if attendee.get("email")
        ]
        location = item.get("location") or item.get("hangoutLink") or "Brak lokalizacji"

        return CalendarMeeting(
            id=str(item.get("id", "")),
            title=str(item.get("summary") or "(Bez tytułu)"),
            start_time=start_time,
            end_time=end_time,
            date_label=date_label,
            organizer=str(organizer),
            attendees=attendees,
            location=str(location),
            ai_briefing="",
            suggested_tasks=[],
        )

    @staticmethod
    def _format_start(raw: str) -> tuple[str, str]:
        if not raw:
            return "", ""

        today = datetime.now(UTC).date()
        if "T" in raw:
            dt = datetime.fromisoformat(raw)
            event_date = dt.date()
            start_time = dt.strftime("%H:%M")
        else:
            event_date = datetime.fromisoformat(raw).date()
            start_time = "Cały dzień"

        if event_date == today:
            date_label = "Dziś"
        elif event_date == today + timedelta(days=1):
            date_label = "Jutro"
        else:
            date_label = event_date.strftime("%d.%m.%Y")

        return start_time, date_label

    @staticmethod
    def _format_time(raw: str) -> str:
        return datetime.fromisoformat(raw).strftime("%H:%M")