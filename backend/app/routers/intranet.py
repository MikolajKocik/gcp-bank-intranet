from typing import Annotated

from fastapi import APIRouter, File, HTTPException, UploadFile, status

from app.models.schemas import (
    CalendarMeeting,
    DashboardSummary,
    DriveDocument,
    EmailItem,
    ProcessedDocumentResult,
    RagMessage,
    RagQueryRequest,
)
from app.services.doc_processor import DocumentService

router = APIRouter(prefix="/api/v1", tags=["intranet"])


@router.get("/dashboard", response_model=DashboardSummary)
def get_dashboard() -> DashboardSummary:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Dashboard aggregation service is not implemented yet.",
    )


@router.get("/gmail/messages", response_model=list[EmailItem])
def list_gmail_messages() -> list[EmailItem]:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Gmail API integration is not implemented yet.",
    )


@router.get("/drive/documents", response_model=list[DriveDocument])
def list_drive_documents() -> list[DriveDocument]:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Google Drive API integration is not implemented yet.",
    )


@router.get("/calendar/events", response_model=list[CalendarMeeting])
def list_calendar_events() -> list[CalendarMeeting]:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Google Calendar API integration is not implemented yet.",
    )


@router.post("/documents/process", response_model=ProcessedDocumentResult)
async def process_document(file: Annotated[UploadFile, File(...)]) -> ProcessedDocumentResult:
    filename = file.filename or ""
    ext = filename.rsplit(".", 1)[-1].upper() if "." in filename else ""
    raw = await file.read()

    if not raw:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    if ext != "CSV":
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail=f"Processing for .{ext.lower() or 'unknown'} files is not implemented yet.",
        )

    try:
        return DocumentService.process_document(filename, raw)
    except ValueError as exc:
        raise HTTPException(400, detail=str(exc)) from exc


@router.post("/knowledge/query", response_model=RagMessage)
def query_knowledge_base(payload: RagQueryRequest) -> RagMessage:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail=f"RAG Knowledge Base (Vertex AI + pgvector) is not implemented yet (query length: {len(payload.question)}).",
    )
