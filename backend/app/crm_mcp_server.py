"""Second independent MCP server exposing Meridian Bank CRM & internal procedures."""

from __future__ import annotations

import os
from typing import Any

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import ValidationError

from app.core.dependencies import get_crm_service
from app.models.schemas import CrmCaseNoteRequest

crm_mcp = MCPServer("meridian-bank-crm")


@crm_mcp.tool()
def lookup_corporate_client(query: str = "") -> list[dict[str, Any]]:
    """Look up corporate banking clients by code (e.g. CORP-1001), company name, or KYC status."""
    profiles = get_crm_service().lookup_corporate_client(query=query)
    return [profile.model_dump() for profile in profiles]


@crm_mcp.tool()
def get_banking_procedure(topic: str = "") -> list[dict[str, Any]]:
    """Retrieve internal Meridian Bank procedures (e.g. KYC, credit limit, AML escalation)."""
    procedures = get_crm_service().get_banking_procedure(topic=topic)
    return [proc.model_dump() for proc in procedures]


@crm_mcp.tool()
def create_crm_case_note(client_code: str, category: str, summary: str) -> dict[str, Any]:
    """Record an operational case note in Meridian Bank CRM for an existing corporate client."""
    try:
        request = CrmCaseNoteRequest(
            client_code=client_code,
            category=category,  # type: ignore[arg-type]
            summary=summary,
        )
        result = get_crm_service().create_case_note(request)
    except (ValidationError, ValueError) as exc:
        raise ToolError(str(exc)) from exc
    return result.model_dump(mode="json")


crm_mcp_transport = os.getenv("CRM_MCP_TRANSPORT", "stdio")
crm_mcp_port = int(os.getenv("CRM_MCP_PORT", "8002"))


if __name__ == "__main__":
    if crm_mcp_transport == "streamable-http":
        crm_mcp.run(transport=crm_mcp_transport, port=crm_mcp_port)
    else:
        crm_mcp.run()
