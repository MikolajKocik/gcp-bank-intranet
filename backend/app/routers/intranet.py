from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.core.dependencies import (
    get_calendar_service,
    get_document_service,
    get_drive_service,
    get_gmail_service,
)
from app.models.schemas import (
    CalendarMeeting,
    DashboardSummary,
    DriveDocument,
    EmailItem,
    ProcessedDocumentResult,
    RagMessage,
    RagQueryRequest,
)
from app.services.calendar_service import CalendarService
from app.services.doc_processor import DocumentService
from app.services.drive_service import DriveService
from app.services.gmail_service import GmailService

router = APIRouter(prefix="/api/v1", tags=["intranet"])

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB
UPLOAD_CHUNK_SIZE = 1024 * 1024  # 1 MB


async def _read_upload_limited(file: UploadFile, max_bytes: int = MAX_UPLOAD_BYTES) -> bytes:
    chunks: list[bytes] = []
    total = 0

    while chunk := await file.read(UPLOAD_CHUNK_SIZE):
        total += len(chunk)
        if total > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail=f"Uploaded file exceeds maximum allowed size of {max_bytes // (1024 * 1024)} MB.",
            )
        chunks.append(chunk)

    return b"".join(chunks)


@router.get("/dashboard", response_model=DashboardSummary)
def get_dashboard() -> DashboardSummary:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Dashboard aggregation service is not implemented yet.",
    )


@router.get("/gmail/messages", response_model=list[EmailItem])
def list_gmail_messages(
    gmail_service: Annotated[GmailService, Depends(get_gmail_service)],
    q: str | None = None,
) -> list[EmailItem]:
    try:
        return gmail_service.list_mail_messages(query=q, max_results=10)
    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc


@router.post("/gmail/messages/{message_id}/analyze", response_model=EmailItem)
def analyze_gmail_message(
    message_id: str,
    gmail_service: Annotated[GmailService, Depends(get_gmail_service)],
    *,
    force: bool = False,
) -> EmailItem:
    try:
        return gmail_service.analyze_message(message_id=message_id, force=force)
    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
    


@router.get("/drive/documents", response_model=list[DriveDocument])
def list_drive_documents(
    drive_service: Annotated[DriveService, Depends(get_drive_service)],
    q: str | None = None,
) -> list[DriveDocument]:
    try:
        return drive_service.list_documents(query=q)
    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc


@router.get("/calendar/events", response_model=list[CalendarMeeting])
def list_calendar_events(
    calendar_service: Annotated[CalendarService, Depends(get_calendar_service)],
) -> list[CalendarMeeting]:
    try:
        return calendar_service.list_upcoming_events()
    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc


@router.post("/documents/process", response_model=ProcessedDocumentResult)
async def process_document(
    file: Annotated[UploadFile, File(...)],
    doc_service: Annotated[DocumentService, Depends(get_document_service)],
) -> ProcessedDocumentResult:
    filename = file.filename or ""
    raw = await _read_upload_limited(file)

    if not raw:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    try:
        return doc_service.process_document(filename, raw)
    except NotImplementedError as exc:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.post("/knowledge/query", response_model=RagMessage)
def query_knowledge_base(payload: RagQueryRequest) -> RagMessage:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail=f"RAG Knowledge Base (Vertex AI + pgvector) is not implemented yet (query length: {len(payload.question)}).",
    )
