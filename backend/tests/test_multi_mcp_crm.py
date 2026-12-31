"""Unit and integration tests for the second Bank CRM MCP server and dual-MCP ADK orchestration."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from google.adk.agents import LlmAgent, SequentialAgent
from google.adk.tools.mcp_tool import McpToolset
from pydantic import ValidationError

from app.core.config import Settings
from app.main import app
from app.models.schemas import CrmCaseNoteRequest
from app.services.adk_agent import (
    CRM_ACTION_TOOLS,
    CRM_READ_ONLY_TOOLS,
    DRAFT_ACTION_TOOLS,
    READ_ONLY_TOOLS,
    build_briefing_pipeline,
)
from app.services.crm_service import CrmService

TEST_AUDIENCE = "https://bank-intranet-backend.example.run.app"
TEST_SCHEDULER_SA = "bank-intranet-scheduler@test-project.iam.gserviceaccount.com"


def _valid_claims() -> dict[str, object]:
    return {
        "iss": "https://accounts.google.com",
        "sub": "109876543210987654321",
        "email": TEST_SCHEDULER_SA,
        "email_verified": True,
        "aud": TEST_AUDIENCE,
    }


def test_crm_service_lookup_procedure_and_case_note_persistence(tmp_path: Path) -> None:
    service = CrmService(tmp_path / "crm.db")

    clients = service.lookup_corporate_client("Baltic")
    assert len(clients) == 1
    assert clients[0].client_code == "CORP-1001"
    assert clients[0].kyc_status == "renewal_due"

    procedures = service.get_banking_procedure("KYC")
    assert any(proc.procedure_id == "PROC-KYC-01" for proc in procedures)

    note = service.create_case_note(
        CrmCaseNoteRequest(
            client_code="CORP-1001",
            category="kyc_review",
            summary="Requested updated KRS and CRBR extract from relationship manager.",
        )
    )
    assert note.note_id.startswith("NOTE-")
    assert note.status == "recorded"

    with pytest.raises(ValueError, match="Unknown corporate client_code"):
        service.create_case_note(
            CrmCaseNoteRequest(
                client_code="CORP-9999",
                category="general",
                summary="Unknown client must fail closed.",
            )
        )


def test_crm_case_note_request_rejects_invalid_client_code() -> None:
    with pytest.raises(ValidationError):
        CrmCaseNoteRequest(
            client_code="INVALID-1",
            category="kyc_review",
            summary="Valid summary text.",
        )


def test_build_briefing_pipeline_wires_two_isolated_mcp_servers() -> None:
    settings = Settings(app_env="production", gemini_model="gemini-2.5-flash")
    pipeline = build_briefing_pipeline(
        settings=settings,
        mcp_url="https://workspace-mcp.meridian.internal/mcp",
        headers={"Authorization": "Bearer workspace-oidc-jwt"},
        crm_mcp_url="https://crm-mcp.meridian.internal/mcp-crm",
        crm_headers={"Authorization": "Bearer crm-oidc-jwt"},
    )

    assert isinstance(pipeline, SequentialAgent)
    analyst, executor = pipeline.sub_agents
    assert isinstance(analyst, LlmAgent)
    assert isinstance(executor, LlmAgent)

    assert len(analyst.tools) == 2
    ws_read, crm_read = analyst.tools
    assert isinstance(ws_read, McpToolset)
    assert isinstance(crm_read, McpToolset)
    assert ws_read.tool_filter == READ_ONLY_TOOLS
    assert crm_read.tool_filter == CRM_READ_ONLY_TOOLS

    assert len(executor.tools) == 2
    ws_action, crm_action = executor.tools
    assert isinstance(ws_action, McpToolset)
    assert isinstance(crm_action, McpToolset)
    assert ws_action.tool_filter == DRAFT_ACTION_TOOLS
    assert crm_action.tool_filter == CRM_ACTION_TOOLS

    all_read = set(ws_read.tool_filter) | set(crm_read.tool_filter)
    all_write = set(ws_action.tool_filter) | set(crm_action.tool_filter)
    assert all_read.isdisjoint(all_write)


def test_mounted_crm_mcp_endpoint_enforces_oidc_and_lists_crm_tools(tmp_path: Path) -> None:
    settings = Settings(
        app_env="production",
        oidc_audience=TEST_AUDIENCE,
        oidc_allowed_emails=TEST_SCHEDULER_SA,
        mcp_allowed_hosts="testserver",
        crm_db_path=str(tmp_path / "crm.db"),
    )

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
            "/mcp-crm",
            headers={"Accept": "application/json, text/event-stream"},
            json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
        )
        assert unauth.status_code == 401

        auth_headers = {
            "Authorization": "Bearer valid.oidc.jwt",
            "Accept": "application/json, text/event-stream",
        }
        init_resp = client.post(
            "/mcp-crm",
            headers=auth_headers,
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
        assert init_resp.status_code == 200
        assert "meridian-bank-crm" in init_resp.text

        tools_resp = client.post(
            "/mcp-crm",
            headers=auth_headers,
            json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        )
        assert tools_resp.status_code == 200
        assert "lookup_corporate_client" in tools_resp.text
        assert "get_banking_procedure" in tools_resp.text
        assert "create_crm_case_note" in tools_resp.text
