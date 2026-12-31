"""FastAPI dependency providers (singleton clients and wired services)."""

from __future__ import annotations

from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from google import genai

from app.core.config import get_settings
from app.services.calendar_service import CalendarService
from app.services.crm_service import CrmService
from app.services.doc_processor import DocumentService
from app.services.drive_service import DriveService
from app.services.gemini_service import GeminiService
from app.services.gmail_service import GmailService
from app.services.idempotency import IdempotencyStore, SqliteIdempotencyStore


@lru_cache
def get_gemini_client() -> genai.Client | None:
    """Create and reuse a single GenAI client across the process lifetime."""
    settings = get_settings()

    if settings.use_vertex_ai and settings.gcp_project_id:
        return genai.Client(
            vertexai=True,
            project=settings.gcp_project_id,
            location=settings.gcp_location,
        )
    if settings.gemini_api_key:
        return genai.Client(api_key=settings.gemini_api_key)
    return None


@lru_cache
def get_gemini_service() -> GeminiService:
    settings = get_settings()
    return GeminiService(client=get_gemini_client(), model=settings.gemini_model)


def get_document_service(
    gemini_service: Annotated[GeminiService, Depends(get_gemini_service)],
) -> DocumentService:
    return DocumentService(gemini_service=gemini_service)


def get_calendar_service() -> CalendarService:
    return CalendarService(settings=get_settings())


def get_drive_service() -> DriveService:
    return DriveService(settings=get_settings())


def get_gmail_service(
    gemini_service: Annotated[GeminiService, Depends(get_gemini_service)],
) -> GmailService:
    return GmailService(settings=get_settings(), gemini_service=gemini_service)


@lru_cache
def get_idempotency_store() -> IdempotencyStore:
    settings = get_settings()
    return SqliteIdempotencyStore(settings.idempotency_db_path)


@lru_cache
def get_crm_service() -> CrmService:
    settings = get_settings()
    return CrmService(settings.crm_db_path)