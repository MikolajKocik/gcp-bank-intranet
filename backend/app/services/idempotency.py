"""Atomic task idempotency store preventing duplicate background task executions."""

from __future__ import annotations

import sqlite3
import threading
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, Protocol

ClaimState = Literal["acquired", "already_processed", "in_progress"]


@dataclass(frozen=True)
class IdempotencyClaim:
    state: ClaimState
    cached_response_json: str | None = None


class IdempotencyStore(Protocol):
    def claim(
        self,
        idempotency_key: str,
        *,
        task_name: str,
        caller_email: str,
    ) -> IdempotencyClaim: ...

    def mark_completed(self, idempotency_key: str, response_json: str) -> None: ...

    def mark_failed(self, idempotency_key: str) -> None: ...


class SqliteIdempotencyStore:
    """Thread-safe, atomic SQLite (WAL) idempotency store for scheduled/webhook tasks.

    Uses BEGIN IMMEDIATE transactions and a PRIMARY KEY constraint on `idempotency_key`
    so concurrent duplicate deliveries cannot run the same task twice.
    """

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
                CREATE TABLE IF NOT EXISTS task_runs (
                    idempotency_key TEXT PRIMARY KEY,
                    task_name TEXT NOT NULL,
                    status TEXT NOT NULL,
                    caller_email TEXT NOT NULL,
                    response_json TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )

    def claim(
        self,
        idempotency_key: str,
        *,
        task_name: str,
        caller_email: str,
    ) -> IdempotencyClaim:
        now = datetime.now(UTC).isoformat()
        with self._lock, self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                row = conn.execute(
                    "SELECT status, response_json FROM task_runs WHERE idempotency_key = ?",
                    (idempotency_key,),
                ).fetchone()

                if row is not None:
                    existing_status, cached_json = str(row[0]), row[1]
                    if existing_status == "completed" and isinstance(cached_json, str):
                        conn.execute("COMMIT")
                        return IdempotencyClaim(
                            state="already_processed",
                            cached_response_json=cached_json,
                        )
                    if existing_status == "in_progress":
                        conn.execute("COMMIT")
                        return IdempotencyClaim(state="in_progress")

                    # Previous run failed: allow safe retry by reclaiming atomically.
                    conn.execute(
                        """
                        UPDATE task_runs
                        SET status = 'in_progress', caller_email = ?, updated_at = ?
                        WHERE idempotency_key = ?
                        """,
                        (caller_email, now, idempotency_key),
                    )
                    conn.execute("COMMIT")
                    return IdempotencyClaim(state="acquired")

                conn.execute(
                    """
                    INSERT INTO task_runs (
                        idempotency_key,
                        task_name,
                        status,
                        caller_email,
                        response_json,
                        created_at,
                        updated_at
                    ) VALUES (?, ?, 'in_progress', ?, NULL, ?, ?)
                    """,
                    (idempotency_key, task_name, caller_email, now, now),
                )
                conn.execute("COMMIT")
                return IdempotencyClaim(state="acquired")
            except Exception:
                conn.execute("ROLLBACK")
                raise

    def mark_completed(self, idempotency_key: str, response_json: str) -> None:
        now = datetime.now(UTC).isoformat()
        with self._lock, self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                conn.execute(
                    """
                    UPDATE task_runs
                    SET status = 'completed', response_json = ?, updated_at = ?
                    WHERE idempotency_key = ?
                    """,
                    (response_json, now, idempotency_key),
                )
                conn.execute("COMMIT")
            except Exception:
                conn.execute("ROLLBACK")
                raise

    def mark_failed(self, idempotency_key: str) -> None:
        now = datetime.now(UTC).isoformat()
        with self._lock, self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                conn.execute(
                    """
                    UPDATE task_runs
                    SET status = 'failed', updated_at = ?
                    WHERE idempotency_key = ?
                    """,
                    (now, idempotency_key),
                )
                conn.execute("COMMIT")
            except Exception:
                conn.execute("ROLLBACK")
                raise
