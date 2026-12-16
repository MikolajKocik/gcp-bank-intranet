import csv
import io

from fastapi import APIRouter, File, HTTPException, UploadFile, status

from app.models.schemas import (
    CalendarMeeting,
    DashboardSummary,
    DriveDocument,
    EmailItem,
    KeyMetric,
    ProcessedDocumentResult,
    RagMessage,
    RagQueryRequest,
)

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
async def process_document(file: UploadFile = File(...)) -> ProcessedDocumentResult:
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
        text = raw.decode("utf-8-sig", errors="replace")
        rows = list(csv.DictReader(io.StringIO(text)))
    except csv.Error as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid CSV file: {exc}",
        ) from exc

    if not rows:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="CSV file contains no data rows.",
        )

    columns = [col for col in rows[0].keys() if col is not None]
    cleaned = [row for row in rows if any(str(v or "").strip() for v in row.values())]
    preview = [{col: str(row.get(col) or "") for col in columns} for row in cleaned[:50]]

    return ProcessedDocumentResult(
        filename=filename,
        file_type="CSV",
        rows_total=len(rows),
        rows_cleaned=len(cleaned),
        anomalies_found=0,
        gemini_summary="",
        key_metrics=[
            KeyMetric(label="Wiersze ogółem", value=str(len(rows))),
            KeyMetric(label="Po czyszczeniu", value=str(len(cleaned))),
            KeyMetric(label="Kolumny", value=str(len(columns))),
            KeyMetric(label="Format", value="CSV"),
        ],
        anomalies=[],
        columns=columns,
        preview_rows=preview,
    )


@router.post("/knowledge/query", response_model=RagMessage)
def query_knowledge_base(payload: RagQueryRequest) -> RagMessage:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail=f"RAG Knowledge Base (Vertex AI + pgvector) is not implemented yet (query length: {len(payload.question)}).",
    )
