"""Gmail API v1 integration service."""

from __future__ import annotations

import html
import logging
from email.utils import parseaddr, parsedate_to_datetime
from typing import Any

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from app.core.config import Settings
from app.core.google_auth import load_credentials
from app.models.schemas import EmailItem

logger = logging.getLogger(__name__)


class GmailService:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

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
            for ref in results.get("messages", []):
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
                emails.append(self._to_email_item(msg))
        except HttpError as exc:
            logger.warning("Gmail API error: %s", exc)
            raise RuntimeError(f"Gmail API request failed: {exc}") from exc
        else:
            return emails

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