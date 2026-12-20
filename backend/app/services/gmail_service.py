"""Gmail API v1 integration service with cached Gemini triage."""

from __future__ import annotations

import html
import logging
from email.utils import parseaddr, parsedate_to_datetime
from typing import Any

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from app.core.config import Settings
from app.core.google_auth import load_credentials
from app.models.schemas import EmailAnalysis, EmailItem, EmailTask
from app.services.gemini_service import GeminiService

logger = logging.getLogger(__name__)

# In-memory cache keyed by Gmail message ID to avoid re-analyzing the same email on refresh.
_EMAIL_ANALYSIS_CACHE: dict[str, EmailAnalysis] = {}
_MAX_AI_ANALYZED_PER_REQUEST = 5


class GmailService:
    def __init__(self, settings: Settings, gemini_service: GeminiService) -> None:
        self._settings = settings
        self._gemini = gemini_service

    def __str__(self) -> str:
        return "Google Gmail service for listing and preparing messages for AI analysis"

    def list_mail_messages(
        self,
        query: str | None = None,
        max_results: int = 15,
    ) -> list[EmailItem]:
        creds = load_credentials(self._settings)
        if not creds:
            raise PermissionError("Not authenticated. Visit /auth/login first.")

        try:
            service = build("gmail", "v1", credentials=creds)
            results = (
                service.users()
                .messages()
                .list(
                    userId="me",
                    labelIds=["INBOX"],
                    maxResults=max_results,
                    q=query or "",
                )
                .execute()
            )

            emails: list[EmailItem] = []
            for idx, ref in enumerate(results.get("messages", [])):
                msg = (
                    service.users()
                    .messages()
                    .get(
                        userId="me",
                        id=ref["id"],
                        format="metadata",
                        metadataHeaders=["From", "Subject", "Date"],
                    )
                    .execute()
                )
                item = self._to_email_item(msg)
                if idx < _MAX_AI_ANALYZED_PER_REQUEST:
                    item = self._enrich_with_ai(item)
                emails.append(item)
        except HttpError as exc:
            logger.warning("Gmail API error: %s", exc)
            raise RuntimeError(f"Gmail API request failed: {exc}") from exc
        else:
            return emails


    def analyze_message(self, message_id: str, *, force: bool = False) -> EmailItem:
        """Fetch a single Gmail message and enrich it with Gemini analysis."""
        creds = load_credentials(self._settings)
        if not creds:
            raise PermissionError("Not authenticated. Visit /auth/login first.")

        if force:
            _EMAIL_ANALYSIS_CACHE.pop(message_id, None)

        try:
            service = build("gmail", "v1", credentials=creds)
            msg = (
                service.users()
                .messages()
                .get(
                    userId="me",
                    id=message_id,
                    format="metadata",
                    metadataHeaders=["From", "Subject", "Date"],
                )
                .execute()
            )
        except HttpError as exc:
            logger.warning("Gmail API error for message %s: %s", message_id, exc)
            raise RuntimeError(f"Gmail API request failed: {exc}") from exc

        item = self._to_email_item(msg)
        return self._enrich_with_ai(item)


    def _enrich_with_ai(self, item: EmailItem) -> EmailItem:
        analysis = _EMAIL_ANALYSIS_CACHE.get(item.id)
        if analysis is None:
            analysis = self._gemini.analyze_email(
                sender=item.sender or item.sender_email,
                subject=item.subject,
                snippet=item.snippet,
            )
            if analysis is not None and item.id:
                _EMAIL_ANALYSIS_CACHE[item.id] = analysis

        if analysis is None:
            return item

        tasks = [
            EmailTask(id=f"{item.id}-t{i}", title=title, due="Do ustalenia", done=False)
            for i, title in enumerate(analysis.tasks, start=1)
        ]
        return item.model_copy(
            update={
                "priority": analysis.priority,
                "category": analysis.category,
                "ai_summary": analysis.ai_summary,
                "requires_action": analysis.requires_action,
                "extracted_tasks": tasks,
            }
        )


    @staticmethod
    def _to_email_item(msg: dict[str, Any]) -> EmailItem:
        if not msg:
            raise ValueError("Gmail message payload cannot be empty.")

        headers = {
            h["name"]: h["value"]
            for h in msg.get("payload", {}).get("headers", [])
            if "name" in h and "value" in h
        }

        sender_name, sender_email = parseaddr(headers.get("From", ""))

        raw_date = headers.get("Date", "")
        received_date = ""
        if raw_date:
            try:
                received_date = parsedate_to_datetime(raw_date).strftime("%d.%m.%Y %H:%M")
            except (TypeError, ValueError):
                received_date = raw_date

        return EmailItem(
            id=str(msg.get("id", "")),
            sender=sender_name or sender_email,
            sender_email=sender_email,
            subject=headers.get("Subject") or "(Bez tematu)",
            received_at=received_date,
            priority="info",
            category="Ogólne",
            snippet=html.unescape(str(msg.get("snippet", ""))),
            ai_summary="",
            requires_action=False,
            extracted_tasks=[],
        )
