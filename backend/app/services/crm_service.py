"""Internal Meridian Bank CRM & Banking Procedures service backed by SQLite (WAL)."""

from __future__ import annotations

import logging
import sqlite3
import threading
import uuid
from datetime import UTC, datetime
from pathlib import Path

from app.models.schemas import (
    BankingProcedure,
    CrmCaseNoteRequest,
    CrmCaseNoteResult,
    CrmClientProfile,
)

logger = logging.getLogger(__name__)

# Synthetic corporate directory for Meridian Bank internal CRM operations (no real PII).
_CORPORATE_CLIENTS: tuple[CrmClientProfile, ...] = (
    CrmClientProfile(
        client_code="CORP-1001",
        company_name="Baltic Logistics Sp. z o.o.",
        segment="Mid-Corporate",
        relationship_manager="anna.kowalska@meridian.bank",
        kyc_status="renewal_due",
        credit_limit_pln=4_500_000,
        open_cases=["KYC-2026-088: annual beneficial ownership review due in 5 business days"],
    ),
    CrmClientProfile(
        client_code="CORP-1002",
        company_name="Nordic Energy Polska S.A.",
        segment="Large-Corporate",
        relationship_manager="piotr.nowak@meridian.bank",
        kyc_status="verified",
        credit_limit_pln=18_000_000,
        open_cases=["CRD-2026-142: revolving facility limit increase request (+2M PLN)"],
    ),
    CrmClientProfile(
        client_code="CORP-1003",
        company_name="Vistula MedTech Sp. z o.o.",
        segment="SME-Plus",
        relationship_manager="marta.zielinska@meridian.bank",
        kyc_status="under_review",
        credit_limit_pln=1_200_000,
        open_cases=["AML-2026-019: cross-border wire source-of-funds verification"],
    ),
)

_BANKING_PROCEDURES: tuple[BankingProcedure, ...] = (
    BankingProcedure(
        procedure_id="PROC-KYC-01",
        title="Annual Corporate KYC & Beneficial Ownership Renewal",
        category="kyc_review",
        summary=(
            "Corporate clients with kyc_status='renewal_due' must submit updated KRS extract "
            "and CRBR confirmation at least 3 business days before expiry. Relationship manager "
            "records a CRM case note and notifies Compliance Ops."
        ),
        escalation_contact="kyc-ops@meridian.bank",
        sla_hours=24,
    ),
    BankingProcedure(
        procedure_id="PROC-CRD-04",
        title="Corporate Credit Limit Increase Approval Matrix",
        category="credit_limit",
        summary=(
            "Increases up to 3M PLN require Senior Risk Analyst sign-off and current Q-1 financial "
            "statements; increases above 3M PLN escalate to the Credit Committee."
        ),
        escalation_contact="credit-risk@meridian.bank",
        sla_hours=48,
    ),
    BankingProcedure(
        procedure_id="PROC-AML-09",
        title="Cross-Border Wire AML Escalation & Hold Protocol",
        category="compliance",
        summary=(
            "Any corporate account with kyc_status='under_review' and flagged cross-border wire "
            "must be escalated immediately to AML Compliance with source-of-funds documentation. "
            "Never disclose internal AML alert details directly to the client."
        ),
        escalation_contact="aml-desk@meridian.bank",
        sla_hours=4,
    ),
)


class CrmService:
    """Thread-safe service for corporate client lookup, procedures, and durable CRM notes."""

    def __init__(self, db_path: str | Path) -> None:
        self._db_path = Path(db_path)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(
            str(self._db_path),
            timeout=5.0,
            isolation_level=None,
            check_same_thread=False,
        )
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA busy_timeout=5000")
        return conn

    def _init_schema(self) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS crm_case_notes (
                    note_id TEXT PRIMARY KEY,
                    client_code TEXT NOT NULL,
                    category TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

    def lookup_corporate_client(self, query: str) -> list[CrmClientProfile]:
        cleaned = query.strip().lower()
        if not cleaned:
            return list(_CORPORATE_CLIENTS)

        matches = [
            client
            for client in _CORPORATE_CLIENTS
            if cleaned in client.client_code.lower()
            or cleaned in client.company_name.lower()
            or cleaned in client.segment.lower()
            or cleaned in client.kyc_status.lower()
        ]
        return matches

    def get_banking_procedure(self, topic: str) -> list[BankingProcedure]:
        cleaned = topic.strip().lower()
        if not cleaned:
            return list(_BANKING_PROCEDURES)

        tokens = [token for token in cleaned.replace("-", " ").split() if token]
        matches = [
            proc
            for proc in _BANKING_PROCEDURES
            if any(
                token in proc.procedure_id.lower()
                or token in proc.title.lower()
                or token in proc.category.lower()
                or token in proc.summary.lower()
                for token in tokens
            )
        ]
        return matches

    def create_case_note(self, request: CrmCaseNoteRequest) -> CrmCaseNoteResult:
        known_codes = {client.client_code for client in _CORPORATE_CLIENTS}
        if request.client_code not in known_codes:
            raise ValueError(f"Unknown corporate client_code: {request.client_code}")

        note_id = f"NOTE-{uuid.uuid4().hex[:10].upper()}"
        created_at = datetime.now(UTC)

        with self._lock, self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                conn.execute(
                    """
                    INSERT INTO crm_case_notes (note_id, client_code, category, summary, created_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        note_id,
                        request.client_code,
                        request.category,
                        request.summary,
                        created_at.isoformat(),
                    ),
                )
                conn.execute("COMMIT")
            except Exception:
                conn.execute("ROLLBACK")
                raise

        logger.info(
            "Recorded CRM case note note_id=%s client_code=%s category=%s",
            note_id,
            request.client_code,
            request.category,
        )
        return CrmCaseNoteResult(
            note_id=note_id,
            client_code=request.client_code,
            category=request.category,
            summary=request.summary,
            created_at=created_at,
        )
