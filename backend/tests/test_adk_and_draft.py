"""Unit tests for Gmail draft creation and ADK SequentialAgent least-privilege separation."""

from __future__ import annotations

import base64
from unittest.mock import MagicMock, patch

import pytest
from google.adk.agents import LlmAgent, SequentialAgent
from google.adk.tools.mcp_tool import McpToolset
from pydantic import ValidationError

from app.core.config import Settings
from app.core.google_auth import GMAIL_COMPOSE_SCOPE
from app.models.schemas import GmailDraftRequest
from app.services.adk_agent import (
    ANALYST_AGENT_NAME,
    DRAFT_ACTION_TOOLS,
    EXECUTOR_AGENT_NAME,
    READ_ONLY_TOOLS,
    build_briefing_pipeline,
    build_intranet_agent,
)
from app.services.gemini_service import GeminiService
from app.services.gmail_service import GmailService


def test_gmail_draft_request_rejects_header_injection() -> None:
    with pytest.raises(ValidationError, match="newline"):
        GmailDraftRequest(
            to="employee@meridian.bank\r\nBcc: attacker@evil.com",
            subject="Daily briefing",
            body="Summary content",
        )

    with pytest.raises(ValidationError, match="newline"):
        GmailDraftRequest(
            to="employee@meridian.bank",
            subject="Line1\nLine2",
            body="Summary content",
        )


def test_gmail_draft_request_rejects_invalid_email() -> None:
    with pytest.raises(ValidationError, match="valid email"):
        GmailDraftRequest(
            to="not-an-email",
            subject="Daily briefing",
            body="Summary content",
        )


def test_create_draft_fails_closed_without_compose_scope() -> None:
    settings = Settings()
    service = GmailService(settings=settings, gemini_service=GeminiService(client=None, model="test"))
    mock_creds = MagicMock(scopes=["https://www.googleapis.com/auth/gmail.messages.readonly"])

    request = GmailDraftRequest(
        to="employee@meridian.bank",
        subject="Poranny briefing",
        body="Podsumowanie dnia.",
    )

    with (
        patch("app.services.gmail_service.load_credentials", return_value=mock_creds),
        pytest.raises(PermissionError, match="gmail.compose"),
    ):
        service.create_draft(request)


def test_create_draft_encodes_mime_and_returns_result() -> None:
    settings = Settings()
    service = GmailService(settings=settings, gemini_service=GeminiService(client=None, model="test"))
    mock_creds = MagicMock(scopes=[GMAIL_COMPOSE_SCOPE])

    mock_gmail_api = MagicMock()
    mock_gmail_api.users().drafts().create().execute.return_value = {
        "id": "r-draft-123",
        "message": {"id": "m-msg-456"},
    }

    request = GmailDraftRequest(
        to="employee@meridian.bank",
        subject="Poranny briefing",
        body="Masz 2 spotkania dzisiaj.",
    )

    with (
        patch("app.services.gmail_service.load_credentials", return_value=mock_creds),
        patch("app.services.gmail_service.build", return_value=mock_gmail_api),
    ):
        result = service.create_draft(request)

    assert result.draft_id == "r-draft-123"
    assert result.message_id == "m-msg-456"
    assert result.to == "employee@meridian.bank"
    assert result.status == "draft_created"

    create_call = mock_gmail_api.users().drafts().create.call_args
    raw_b64 = create_call.kwargs["body"]["message"]["raw"]
    decoded = base64.urlsafe_b64decode(raw_b64).decode("utf-8")
    assert "To: employee@meridian.bank" in decoded
    assert "Masz 2 spotkania dzisiaj." in decoded


def test_build_intranet_agent_defaults_to_read_only_allowlist() -> None:
    settings = Settings(app_env="production", gemini_model="gemini-2.5-flash")
    agent = build_intranet_agent(
        settings=settings,
        mcp_url="https://mcp.meridian.internal/mcp",
        headers={"Authorization": "Bearer test-oidc-jwt"},
    )

    assert isinstance(agent, LlmAgent)
    assert len(agent.tools) == 1
    toolset = agent.tools[0]
    assert isinstance(toolset, McpToolset)
    assert toolset.tool_filter == READ_ONLY_TOOLS
    assert "create_gmail_draft" not in toolset.tool_filter


def test_build_briefing_pipeline_enforces_separation_of_duties() -> None:
    settings = Settings(app_env="production", gemini_model="gemini-2.5-flash")
    pipeline = build_briefing_pipeline(
        settings=settings,
        mcp_url="https://mcp.meridian.internal/mcp",
        headers={"Authorization": "Bearer test-oidc-jwt"},
    )

    assert isinstance(pipeline, SequentialAgent)
    assert len(pipeline.sub_agents) == 2

    analyst, executor = pipeline.sub_agents
    assert isinstance(analyst, LlmAgent)
    assert isinstance(executor, LlmAgent)

    assert analyst.name == ANALYST_AGENT_NAME
    assert analyst.output_key == "daily_briefing"
    analyst_toolset = analyst.tools[0]
    assert isinstance(analyst_toolset, McpToolset)
    assert analyst_toolset.tool_filter == READ_ONLY_TOOLS

    assert executor.name == EXECUTOR_AGENT_NAME
    executor_toolset = executor.tools[0]
    assert isinstance(executor_toolset, McpToolset)
    assert executor_toolset.tool_filter == DRAFT_ACTION_TOOLS
    assert set(analyst_toolset.tool_filter).isdisjoint(set(executor_toolset.tool_filter))


def test_build_briefing_pipeline_rejects_insecure_http_and_missing_auth_in_production() -> None:
    settings = Settings(app_env="production", gemini_model="gemini-2.5-flash")

    with pytest.raises(ValueError, match="HTTPS"):
        build_briefing_pipeline(
            settings=settings,
            mcp_url="http://127.0.0.1:8001/mcp",
            headers={"Authorization": "Bearer test-oidc-jwt"},
        )

    with pytest.raises(ValueError, match="Authorization"):
        build_briefing_pipeline(
            settings=settings,
            mcp_url="https://mcp.meridian.internal/mcp",
            headers=None,
        )
