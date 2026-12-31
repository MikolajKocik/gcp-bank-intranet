"""MCP server exposing Bank Employee Intranet Workspace tools over JSON-RPC."""

from __future__ import annotations

import os
from typing import Any

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import ValidationError

from app.core.dependencies import (
    get_calendar_service,
    get_drive_service,
    get_gemini_service,
    get_gmail_service,
)
from app.models.schemas import GmailDraftRequest

mcp = MCPServer("meridian-bank-intranet")


@mcp.tool()
def list_calendar_events(max_results: int = 10) -> list[dict[str, Any]]:
    """List upcoming Google Calendar meetings for the authenticated employee."""
    try:
        meetings = get_calendar_service().list_upcoming_events(max_results=max_results)
    except (PermissionError, RuntimeError) as exc:
        raise ToolError(str(exc)) from exc
    return [meeting.model_dump() for meeting in meetings]


@mcp.tool()
def list_documents_from_drive(
    max_results: int = 20,
    query: str | None = None,
) -> list[dict[str, Any]]:
    """List recent PDF, XLSX, DOCX, and CSV documents from Google Drive."""
    try:
        documents = get_drive_service().list_documents(max_results=max_results, query=query)
    except (PermissionError, RuntimeError) as exc:
        raise ToolError(str(exc)) from exc
    return [doc.model_dump() for doc in documents]


@mcp.tool()
def list_gmail_inbox_messages(
    query: str | None = None,
    max_results: int = 15,
) -> list[dict[str, Any]]:
    """List recent Gmail inbox messages with AI priority, summary, and extracted tasks."""
    try:
        gmail_service = get_gmail_service(get_gemini_service())
        messages = gmail_service.list_mail_messages(query=query, max_results=max_results)
    except (PermissionError, RuntimeError) as exc:
        raise ToolError(str(exc)) from exc
    return [msg.model_dump() for msg in messages]


@mcp.tool()
def create_gmail_draft(to: str, subject: str, body: str) -> dict[str, Any]:
    """Create a Gmail draft email for employee review without sending it."""
    try:
        request = GmailDraftRequest(to=to, subject=subject, body=body)
        gmail_service = get_gmail_service(get_gemini_service())
        draft = gmail_service.create_draft(request)
    except (ValidationError, PermissionError, RuntimeError) as exc:
        raise ToolError(str(exc)) from exc
    return draft.model_dump()


mcp_transport = os.getenv("MCP_TRANSPORT", "stdio")
mcp_port = int(os.getenv("MCP_PORT", "8001"))


if __name__ == "__main__":
    if mcp_transport == "streamable-http":
        mcp.run(transport=mcp_transport, port=mcp_port)
    else:
        mcp.run()
