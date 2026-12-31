"""Tests for OIDC-authenticated Cloud Pub/Sub Gmail push webhook and idempotent delivery."""

from __future__ import annotations

import base64
import json
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.core.dependencies import get_idempotency_store
from app.main import app
from app.models.schemas import BriefingPipelineResult
from app.services.idempotency import SqliteIdempotencyStore

TEST_AUDIENCE = "https://bank-intranet-backend.example.run.app"
TEST_PUBSUB_SA = "bank-intranet-pubsub-push@test-project.iam.gserviceaccount.com"
TEST_SUBSCRIPTION = "projects/test-project/subscriptions/gmail-push-sub"


def _encode_pubsub_data(payload: dict[str, object]) -> str:
    return base64.b64encode(json.dumps(payload).encode("utf-8")).decode("ascii")


def _make_envelope(
    *,
    message_id: str = "pubsub-msg-001",
    subscription: str = TEST_SUBSCRIPTION,
    data: str | None = None,
) -> dict[str, object]:
    encoded = data if data is not None else _encode_pubsub_data(
        {"emailAddress": "employee@meridian.bank", "historyId": 987654}
    )
    return {
        "message": {
            "data": encoded,
            "messageId": message_id,
            "publishTime": "2026-12-31T17:00:00Z",
        },
        "subscription": subscription,
    }


def _valid_claims(email: str = TEST_PUBSUB_SA) -> dict[str, object]:
    return {
        "iss": "https://accounts.google.com",
        "sub": "111222333444555666777",
        "email": email,
        "email_verified": True,
        "aud": TEST_AUDIENCE,
    }


@pytest.fixture
def pubsub_client(tmp_path: Path):
    settings = Settings(
        app_env="production",
        oidc_audience=TEST_AUDIENCE,
        oidc_allowed_emails=TEST_PUBSUB_SA,
        pubsub_expected_subscription=TEST_SUBSCRIPTION,
        mcp_server_url=f"{TEST_AUDIENCE}/mcp",
        crm_mcp_server_url=f"{TEST_AUDIENCE}/mcp-crm",
        idempotency_db_path=str(tmp_path / "pubsub_idempotency.db"),
    )
    store = SqliteIdempotencyStore(settings.idempotency_db_path)

    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_idempotency_store] = lambda: store
    try:
        with TestClient(app) as client:
            yield client, settings, store
    finally:
        app.dependency_overrides.clear()


def test_pubsub_webhook_rejects_missing_oidc_token(pubsub_client) -> None:
    client, _, _ = pubsub_client
    resp = client.post("/webhooks/pubsub/gmail", json=_make_envelope())
    assert resp.status_code == 401


def test_pubsub_webhook_forbids_wrong_subscription(pubsub_client) -> None:
    client, _, _ = pubsub_client
    with patch(
        "app.core.security.google_id_token.verify_oauth2_token",
        return_value=_valid_claims(),
    ):
        resp = client.post(
            "/webhooks/pubsub/gmail",
            headers={"Authorization": "Bearer valid.pubsub.jwt"},
            json=_make_envelope(subscription="projects/other/subscriptions/rogue-sub"),
        )
    assert resp.status_code == 403


def test_pubsub_webhook_rejects_malformed_base64_payload(pubsub_client) -> None:
    client, _, _ = pubsub_client
    with patch(
        "app.core.security.google_id_token.verify_oauth2_token",
        return_value=_valid_claims(),
    ):
        resp = client.post(
            "/webhooks/pubsub/gmail",
            headers={"Authorization": "Bearer valid.pubsub.jwt"},
            json=_make_envelope(data="!!!not-base64!!!"),
        )
    assert resp.status_code == 400


def test_pubsub_webhook_processes_once_and_acks_duplicate_delivery(pubsub_client) -> None:
    client, _, _ = pubsub_client
    pipeline_mock = AsyncMock(
        return_value=BriefingPipelineResult(
            briefing="Wykryto pilny mail od Baltic Logistics (CORP-1001).",
            action_summary="Brak jawnego polecenia zapisu — akcje pominięte.",
            tools_called=["list_gmail_inbox_messages", "lookup_corporate_client"],
        )
    )

    with (
        patch(
            "app.core.security.google_id_token.verify_oauth2_token",
            return_value=_valid_claims(),
        ),
        patch("app.routers.webhooks.run_briefing_pipeline", pipeline_mock),
    ):
        first = client.post(
            "/webhooks/pubsub/gmail",
            headers={"Authorization": "Bearer valid.pubsub.jwt"},
            json=_make_envelope(message_id="msg-dup-42"),
        )
        second = client.post(
            "/webhooks/pubsub/gmail",
            headers={"Authorization": "Bearer valid.pubsub.jwt"},
            json=_make_envelope(message_id="msg-dup-42"),
        )

    assert first.status_code == 200
    first_body = first.json()
    assert first_body["status"] == "processed"
    assert first_body["message_id"] == "msg-dup-42"
    assert first_body["history_id"] == "987654"
    assert first_body["email_address"] == "employee@meridian.bank"
    assert first_body["tools_called"] == ["list_gmail_inbox_messages", "lookup_corporate_client"]

    assert second.status_code == 200
    assert second.json()["status"] == "already_processed"
    assert pipeline_mock.await_count == 1


def test_pubsub_webhook_returns_502_on_transient_failure_and_allows_retry(pubsub_client) -> None:
    client, _, _ = pubsub_client
    pipeline_mock = AsyncMock(
        side_effect=[
            RuntimeError("Downstream MCP timeout"),
            BriefingPipelineResult(
                briefing="Przetworzono po ponowieniu.",
                action_summary="Brak akcji.",
                tools_called=["list_gmail_inbox_messages"],
            ),
        ]
    )

    with (
        patch(
            "app.core.security.google_id_token.verify_oauth2_token",
            return_value=_valid_claims(),
        ),
        patch("app.routers.webhooks.run_briefing_pipeline", pipeline_mock),
    ):
        failed = client.post(
            "/webhooks/pubsub/gmail",
            headers={"Authorization": "Bearer valid.pubsub.jwt"},
            json=_make_envelope(message_id="msg-retry-7"),
        )
        retried = client.post(
            "/webhooks/pubsub/gmail",
            headers={"Authorization": "Bearer valid.pubsub.jwt"},
            json=_make_envelope(message_id="msg-retry-7"),
        )

    assert failed.status_code == 502
    assert retried.status_code == 200
    assert retried.json()["status"] == "processed"
    assert pipeline_mock.await_count == 2
