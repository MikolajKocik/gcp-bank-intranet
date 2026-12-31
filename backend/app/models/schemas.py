from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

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


class GmailDraftRequest(BaseModel):
    to: str = Field(..., min_length=3, max_length=254)
    subject: str = Field(..., min_length=1, max_length=255)
    body: str = Field(..., min_length=1, max_length=20_000)

    @field_validator("to", "subject")
    @classmethod
    def reject_header_injection(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace only.")
        if "\r" in cleaned or "\n" in cleaned:
            raise ValueError("Header fields must not contain newline characters.")
        return cleaned

    @field_validator("to")
    @classmethod
    def validate_recipient_email(cls, value: str) -> str:
        local, sep, domain = value.partition("@")
        if not sep or not local or "." not in domain or " " in value:
            raise ValueError("Recipient must be a valid email address.")
        return value

    @field_validator("body")
    @classmethod
    def validate_body_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Draft body cannot be empty or whitespace only.")
        return value


class GmailDraftResult(BaseModel):
    draft_id: str
    message_id: str
    to: str
    subject: str
    status: Literal["draft_created"] = "draft_created"


class BriefingPipelineResult(BaseModel):
    briefing: str
    action_summary: str
    tools_called: list[str] = Field(default_factory=list)


class DailyBriefingTaskRequest(BaseModel):
    prompt: str | None = Field(default=None, min_length=1, max_length=4000)
    run_date: date | None = None
    idempotency_key: str | None = Field(
        default=None,
        min_length=1,
        max_length=128,
        pattern=r"^[A-Za-z0-9._:-]+$",
    )

    @field_validator("prompt")
    @classmethod
    def validate_prompt_not_blank(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Prompt cannot be empty or whitespace only.")
        return cleaned


class DailyBriefingTaskResponse(BaseModel):
    status: Literal["completed", "already_processed"]
    idempotency_key: str
    executed_at: datetime
    caller_email: str
    briefing: str
    action_summary: str
    tools_called: list[str] = Field(default_factory=list)


CrmCaseCategory = Literal["kyc_review", "credit_limit", "complaint", "compliance", "general"]


class CrmClientProfile(BaseModel):
    client_code: str
    company_name: str
    segment: str
    relationship_manager: str
    kyc_status: Literal["verified", "renewal_due", "under_review"]
    credit_limit_pln: int
    open_cases: list[str] = Field(default_factory=list)


class BankingProcedure(BaseModel):
    procedure_id: str
    title: str
    category: str
    summary: str
    escalation_contact: str
    sla_hours: int


class CrmCaseNoteRequest(BaseModel):
    client_code: str = Field(..., pattern=r"^CORP-\d{4}$")
    category: CrmCaseCategory
    summary: str = Field(..., min_length=5, max_length=2000)

    @field_validator("summary")
    @classmethod
    def validate_summary_not_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 5:
            raise ValueError("Case note summary must contain at least 5 non-whitespace characters.")
        return cleaned


class CrmCaseNoteResult(BaseModel):
    note_id: str
    client_code: str
    category: CrmCaseCategory
    summary: str
    created_at: datetime
    status: Literal["recorded"] = "recorded"


class PubSubPushMessage(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    data: str = Field(..., min_length=1, max_length=65_536)
    message_id: str = Field(..., alias="messageId", min_length=1, max_length=128)
    publish_time: str | None = Field(default=None, alias="publishTime")
    attributes: dict[str, str] = Field(default_factory=dict)


class PubSubPushEnvelope(BaseModel):
    message: PubSubPushMessage
    subscription: str = Field(..., min_length=1, max_length=512)


class GmailWatchPayload(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    email_address: str = Field(..., alias="emailAddress", min_length=3, max_length=254)
    history_id: str = Field(..., alias="historyId", min_length=1, max_length=64)

    @field_validator("history_id", mode="before")
    @classmethod
    def coerce_history_id_to_str(cls, value: object) -> str:
        if isinstance(value, int) and not isinstance(value, bool):
            return str(value)
        if isinstance(value, str):
            cleaned = value.strip()
            if cleaned:
                return cleaned
        raise ValueError("historyId must be a non-empty string or integer.")


class PubSubGmailWebhookResponse(BaseModel):
    status: Literal["processed", "already_processed"]
    message_id: str
    history_id: str
    email_address: str
    caller_email: str
    processed_at: datetime
    briefing: str
    action_summary: str
    tools_called: list[str] = Field(default_factory=list)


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
