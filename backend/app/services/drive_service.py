"""Google Drive API v3 integration service."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Literal

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from app.core.config import Settings
from app.core.google_auth import load_credentials
from app.models.schemas import DriveDocument

logger = logging.getLogger(__name__)

DocumentMimeType = Literal["PDF", "XLSX", "DOCX", "CSV"]

MIME_TYPE_MAP: dict[str, DocumentMimeType] = {
    "application/pdf": "PDF",
    "text/csv": "CSV",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "XLSX",
    "application/vnd.google-apps.spreadsheet": "XLSX",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "DOCX",
    "application/vnd.google-apps.document": "DOCX",
}


class DriveService:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def __str__(self) -> str:
        return "Google Drive service for listing and preparing documents for AI analysis"

    def list_documents(
        self,
        max_results: int = 20,
        query: str | None = None,
    ) -> list[DriveDocument]:
        creds = load_credentials(self._settings)
        if not creds:
            raise PermissionError("Not authenticated. Visit /auth/login first.")

        q_parts = [
            "trashed = false",
            "mimeType != 'application/vnd.google-apps.folder'",
        ]
        if query and query.strip():
            safe_query = query.strip().replace("\\", "\\\\").replace("'", "\\'")
            q_parts.append(f"name contains '{safe_query}'")

        try:
            service = build("drive", "v3", credentials=creds)
            response = (
                service.files()
                .list(
                    q=" and ".join(q_parts),
                    spaces="drive",
                    pageSize=max_results,
                    orderBy="modifiedTime desc",
                    fields="files(id, name, mimeType, modifiedTime, size, owners(displayName, emailAddress))",
                )
                .execute()
            )
        except HttpError as exc:
            logger.warning("Google Drive API error: %s", exc)
            raise RuntimeError(f"Google Drive API request failed: {exc}") from exc

        documents: list[DriveDocument] = []
        for item in response.get("files", []):
            doc = self._to_document(item)
            if doc is not None:
                documents.append(doc)
        return documents

    @staticmethod
    def _to_document(item: dict[str, Any]) -> DriveDocument | None:
        mapped_mime = MIME_TYPE_MAP.get(str(item.get("mimeType", "")))
        if mapped_mime is None:
            return None

        owners = item.get("owners", [])
        owner = "Nieznany"
        if owners:
            first_owner = owners[0]
            owner = str(first_owner.get("displayName") or first_owner.get("emailAddress") or owner)

        modified_raw = str(item.get("modifiedTime", ""))
        modified_at = (
            datetime.fromisoformat(modified_raw).strftime("%d.%m.%Y %H:%M")
            if modified_raw
            else ""
        )

        return DriveDocument(
            id=str(item.get("id", "")),
            name=str(item.get("name", "(Bez nazwy)")),
            mime_type=mapped_mime,
            category="Dokument",
            owner=owner,
            modified_at=modified_at,
            size=DriveService._format_size(item.get("size")),
            indexed_status="pending",
            ai_summary="",
            extracted_entities=[],
        )

    @staticmethod
    def _format_size(raw_size: str | int | None) -> str:
        if raw_size is None:
            return "—"
        try:
            size_bytes = int(raw_size)
        except (TypeError, ValueError):
            return "—"

        if size_bytes < 1024:
            return f"{size_bytes} B"
        if size_bytes < 1024 * 1024:
            return f"{size_bytes / 1024:.1f} KB"
        return f"{size_bytes / (1024 * 1024):.1f} MB"
