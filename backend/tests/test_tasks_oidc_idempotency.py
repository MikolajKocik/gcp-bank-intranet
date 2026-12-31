"""Tests for OIDC JWT verification, /tasks/daily-briefing idempotency, /mcp auth, and Secret Manager OAuth."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.core.dependencies import get_idempotency_store
from app.core.google_auth import load_credentials
from app.main import app
from app.models.schemas import BriefingPipelineResult
from app.services.idempotency import SqliteIdempotencyStore

TEST_AUDIENCE = "https://bank-intranet-backend.example.run.app"
TEST_SCHEDULER_SA = "bank-intranet-scheduler@test-project.iam.gserviceaccount.com"


def _make_settings(tmp_path: Path, **overrides: object) -> Settings:
    defaults: dict[str, object] = {
        "app_env": "production",
        "oidc_audience": TEST_AUDIENCE,
        "oidc_allowed_emails": TEST_SCHEDULER_SA,
        "mcp_server_url": f"{TEST_AUDIENCE}/mcp",
        "idempotency_db_path": str(tmp_path / "idempotency.db"),
    }
    defaults.update(overrides)
    return Settings(**defaults)


def _valid_claims(email: str = TEST_SCHEDULER_SA) -> dict[str, object]:
    return {
        "iss": "https://accounts.google.com",
        "sub": "109876543210987654321",
        "email": email,
        "email_verified": True,
        "aud": TEST_AUDIENCE,
    }


@pytest.fixture
def configured_client(tmp_path: Path):
    settings = _make_settings(tmp_path)
    store = SqliteIdempotencyStore(settings.idempotency_db_path)

    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_idempotency_store] = lambda: store
    try:
        with TestClient(app) as client:
            yield client, settings, store
    finally:
        app.dependency_overrides.clear()


def test_daily_briefing_rejects_missing_authorization_header(configured_client) -> None:
    client, _, _ = configured_client
    response = client.post("/tasks/daily-briefing", json={})

    assert response.status_code == 401
    assert response.headers.get("www-authenticate") == "Bearer"


def test_daily_briefing_rejects_invalid_oidc_token(configured_client) -> None:
    client, _, _ = configured_client
    with patch(
        "app.core.security.google_id_token.verify_oauth2_token",
        side_effect=ValueError("Invalid signature"),
    ):
        response = client.post(
            "/tasks/daily-briefing",
            headers={"Authorization": "Bearer invalid.jwt.token"},
            json={},
        )

    assert response.status_code == 401


def test_daily_briefing_forbids_unlisted_service_account(configured_client) -> None:
    client, _, _ = configured_client
    with patch(
        "app.core.security.google_id_token.verify_oauth2_token",
        return_value=_valid_claims(email="attacker@other-project.iam.gserviceaccount.com"),
    ):
        response = client.post(
            "/tasks/daily-briefing",
            headers={"Authorization": "Bearer valid.but.unauthorized"},
            json={},
        )

    assert response.status_code == 403


def test_daily_briefing_fails_closed_when_oidc_audience_unconfigured(tmp_path: Path) -> None:
    settings = _make_settings(tmp_path, oidc_audience="")
    store = SqliteIdempotencyStore(settings.idempotency_db_path)
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_idempotency_store] = lambda: store
    try:
        with TestClient(app) as client:
            response = client.post(
                "/tasks/daily-briefing",
                headers={"Authorization": "Bearer some.token"},
                json={},
            )
        assert response.status_code == 503
    finally:
        app.dependency_overrides.clear()


def test_daily_briefing_executes_once_and_replays_idempotently(configured_client) -> None:
    client, _, _ = configured_client
    pipeline_mock = AsyncMock(
        return_value=BriefingPipelineResult(
            briefing="Masz 2 spotkania i 1 pilny dokument.",
            action_summary="Brak odbiorcy — szkic pominięty.",
            tools_called=["list_calendar_events", "list_documents_from_drive"],
        )
    )

    with (
        patch(
            "app.core.security.google_id_token.verify_oauth2_token",
            return_value=_valid_claims(),
        ),
        patch("app.routers.tasks.run_briefing_pipeline", pipeline_mock),
    ):
        first = client.post(
            "/tasks/daily-briefing",
            headers={"Authorization": "Bearer valid.oidc.jwt"},
            json={"run_date": "2026-12-31"},
        )
        second = client.post(
            "/tasks/daily-briefing",
            headers={"Authorization": "Bearer valid.oidc.jwt"},
            json={"run_date": "2026-12-31"},
        )

    assert first.status_code == 200
    first_body = first.json()
    assert first_body["status"] == "completed"
    assert first_body["idempotency_key"] == "daily-briefing:2026-12-31"
    assert first_body["caller_email"] == TEST_SCHEDULER_SA
    assert first_body["tools_called"] == ["list_calendar_events", "list_documents_from_drive"]

    assert second.status_code == 200
    second_body = second.json()
    assert second_body["status"] == "already_processed"
    assert second_body["briefing"] == first_body["briefing"]
    assert pipeline_mock.await_count == 1


def test_daily_briefing_allows_retry_after_failure(configured_client) -> None:
    client, _, _ = configured_client
    pipeline_mock = AsyncMock(
        side_effect=[
            RuntimeError("Transient Vertex AI timeout"),
            BriefingPipelineResult(
                briefing="Raport po ponowieniu.",
                action_summary="Szkic pominięty.",
                tools_called=["list_calendar_events"],
            ),
        ]
    )

    with (
        patch(
            "app.core.security.google_id_token.verify_oauth2_token",
            return_value=_valid_claims(),
        ),
        patch("app.routers.tasks.run_briefing_pipeline", pipeline_mock),
    ):
        failed = client.post(
            "/tasks/daily-briefing",
            headers={
                "Authorization": "Bearer valid.oidc.jwt",
                "X-Idempotency-Key": "briefing-retry-case",
            },
            json={},
        )
        retried = client.post(
            "/tasks/daily-briefing",
            headers={
                "Authorization": "Bearer valid.oidc.jwt",
                "X-Idempotency-Key": "briefing-retry-case",
            },
            json={},
        )

    assert failed.status_code == 502
    assert retried.status_code == 200
    assert retried.json()["status"] == "completed"
    assert pipeline_mock.await_count == 2


def test_daily_briefing_rejects_concurrent_in_progress_run(configured_client) -> None:
    client, _, store = configured_client
    claim = store.claim(
        "briefing-inflight",
        task_name="daily-briefing",
        caller_email=TEST_SCHEDULER_SA,
    )
    assert claim.state == "acquired"

    with patch(
        "app.core.security.google_id_token.verify_oauth2_token",
        return_value=_valid_claims(),
    ):
        response = client.post(
            "/tasks/daily-briefing",
            headers={
                "Authorization": "Bearer valid.oidc.jwt",
                "X-Idempotency-Key": "briefing-inflight",
            },
            json={},
        )

    assert response.status_code == 409


def test_mounted_mcp_endpoint_requires_oidc_bearer_token(tmp_path: Path) -> None:
    settings = _make_settings(tmp_path, mcp_allowed_hosts="testserver")
    with (
        patch("app.core.security.get_settings", return_value=settings),
        patch("app.main.get_settings", return_value=settings),
        patch(
            "app.core.security.google_id_token.verify_oauth2_token",
            return_value=_valid_claims(),
        ),
        TestClient(app) as client,
    ):
        unauth = client.post(
            "/mcp",
            headers={"Accept": "application/json, text/event-stream"},
            json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
        )
        assert unauth.status_code == 401
        assert unauth.headers.get("www-authenticate") == "Bearer"

        auth_resp = client.post(
            "/mcp",
            headers={
                "Authorization": "Bearer valid.oidc.jwt",
                "Accept": "application/json, text/event-stream",
            },
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2025-03-26",
                    "capabilities": {},
                    "clientInfo": {"name": "pytest", "version": "1.0.0"},
                },
            },
        )
        assert auth_resp.status_code == 200
        assert "meridian-bank-intranet" in auth_resp.text


def test_load_credentials_supports_secret_manager_json_and_readonly_mount(tmp_path: Path) -> None:
    token_payload = {
        "token": "access-token",
        "refresh_token": "refresh-token",
        "token_uri": "https://oauth2.googleapis.com/token",
        "client_id": "client-id",
        "client_secret": "client-secret",
        "scopes": ["https://www.googleapis.com/auth/calendar.readonly"],
    }

    mock_creds = MagicMock(expired=False, valid=True)
    settings_env = Settings(google_oauth_token_json=json.dumps(token_payload))
    with patch(
        "app.core.google_auth.Credentials.from_authorized_user_info",
        return_value=mock_creds,
    ) as from_info:
        creds = load_credentials(settings_env)
    assert creds is mock_creds
    from_info.assert_called_once()

    token_file = tmp_path / "token.json"
    token_file.write_text(json.dumps(token_payload), encoding="utf-8")
    expired_creds = MagicMock(expired=True, refresh_token="rt", valid=True)
    expired_creds.to_json.return_value = json.dumps(token_payload)

    settings_file = Settings(google_oauth_token_json="", google_token_path=str(token_file))
    with (
        patch(
            "app.core.google_auth.Credentials.from_authorized_user_file",
            return_value=expired_creds,
        ),
        patch.object(Path, "write_text", side_effect=OSError("Read-only file system")),
    ):
        refreshed = load_credentials(settings_file)

    assert refreshed is expired_creds
    expired_creds.refresh.assert_called_once()
