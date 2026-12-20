from typing import Literal

from pydantic import BaseModel, Field

PriorityLevel = Literal["urgent", "attention", "info"]


class DashboardNotification(BaseModel):
    id: str
    source: Literal["Gmail AI", "Google Drive", "Calendar", "Knowledge Base"]
    title: str
    detail: str
    time: str
    priority: PriorityLevel


class Announcement(BaseModel):
    id: str
    title: str
    category: str
    date: str


class DashboardSummary(BaseModel):
    employee_name: str
    department: str
    urgent_emails: int
    meetings_today: int
    open_tasks: int
    indexed_documents: int
    notifications: list[DashboardNotification]
    announcements: list[Announcement]


class EmailTask(BaseModel):
    id: str
    title: str
    due: str
    done: bool


class EmailItem(BaseModel):
    id: str
    sender: str
    sender_email: str
    subject: str
    received_at: str
    priority: PriorityLevel
    category: str
    snippet: str
    ai_summary: str
    requires_action: bool
    extracted_tasks: list[EmailTask]


class EmailAnalysis(BaseModel):
    priority: PriorityLevel
    category: str
    ai_summary: str
    requires_action: bool
    tasks: list[str] = Field(default_factory=list)


class DriveDocument(BaseModel):
    id: str
    name: str
    mime_type: Literal["PDF", "XLSX", "DOCX", "CSV"]
    category: str
    owner: str
    modified_at: str
    size: str
    indexed_status: Literal["indexed", "processing", "pending"]
    ai_summary: str
    extracted_entities: list[str]


class SuggestedTask(BaseModel):
    id: str
    title: str
    added: bool


class CalendarMeeting(BaseModel):
    id: str
    title: str
    start_time: str
    end_time: str
    date_label: str
    organizer: str
    attendees: list[str]
    location: str
    ai_briefing: str
    suggested_tasks: list[SuggestedTask]


class KeyMetric(BaseModel):
    label: str
    value: str


class ProcessedDocumentResult(BaseModel):
    filename: str
    file_type: str
    rows_total: int
    rows_cleaned: int
    anomalies_found: int
    gemini_summary: str
    key_metrics: list[KeyMetric]
    anomalies: list[str]
    columns: list[str]
    preview_rows: list[dict[str, str | int | float]]
    hash: str


class RagQueryRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=2000)


class RagSource(BaseModel):
    document_title: str
    section: str
    similarity: float
    excerpt: str


class RagMessage(BaseModel):
    id: str
    role: Literal["assistant"] = "assistant"
    content: str
    timestamp: str
    sources: list[RagSource] = Field(default_factory=list)
