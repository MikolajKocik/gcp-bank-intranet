"""Google ADK agents connected to the Bank Employee Intranet MCP server over HTTPS/HTTP."""

from __future__ import annotations

import logging
import os
from urllib.parse import urlparse

from google.adk.agents import LlmAgent, SequentialAgent
from google.adk.runners import Runner
from google.adk.sessions import BaseSessionService, InMemorySessionService
from google.adk.tools.mcp_tool import McpToolset, StreamableHTTPConnectionParams
from google.genai import types

from app.core.config import Settings, get_settings
from app.models.schemas import BriefingPipelineResult
from app.utils.agent_utils import Prompts, load_prompt_from_yaml

logger = logging.getLogger(__name__)

APP_NAME = "meridian_bank_intranet"
DEFAULT_BRIEFING_PROMPT = (
    "Sprawdź najbliższe spotkania w kalendarzu, najnowsze dokumenty na Google Drive "
    "oraz pilne wiadomości w Gmailu i przygotuj zwięzły poranny briefing operacyjny."
)

# Explicit least-privilege tool allowlists for separation of duties across MCP servers.
READ_ONLY_TOOLS: list[str] = [
    "list_calendar_events",
    "list_documents_from_drive",
    "list_gmail_inbox_messages",
]
DRAFT_ACTION_TOOLS: list[str] = [
    "create_gmail_draft",
]
CRM_READ_ONLY_TOOLS: list[str] = [
    "lookup_corporate_client",
    "get_banking_procedure",
]
CRM_ACTION_TOOLS: list[str] = [
    "create_crm_case_note",
]

ANALYST_AGENT_NAME = "intranet_analyst"
EXECUTOR_AGENT_NAME = "draft_executor"


def configure_adk_env(settings: Settings) -> None:
    """Propagate Pydantic Settings into environment variables read by Google ADK.

    Intended to be invoked once during application startup (`lifespan`).
    """
    if settings.use_vertex_ai and settings.gcp_project_id:
        os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "TRUE")
        os.environ.setdefault("GOOGLE_CLOUD_PROJECT", settings.gcp_project_id)
        os.environ.setdefault("GOOGLE_CLOUD_LOCATION", settings.gcp_location)
    elif settings.gemini_api_key:
        os.environ.setdefault("GOOGLE_API_KEY", settings.gemini_api_key)
        os.environ.setdefault("GEMINI_API_KEY", settings.gemini_api_key)
    else:
        raise RuntimeError(
            "Gemini credentials are not configured. Set GEMINI_API_KEY or USE_VERTEX_AI."
        )


def _resolve_and_validate_mcp_url(settings: Settings, mcp_url: str | None) -> str:
    """Resolve and validate the MCP server URL (fail-closed: HTTPS required outside local)."""
    url = (mcp_url or settings.mcp_server_url or os.getenv("MCP_SERVER_URL", "")).strip()
    if not url:
        raise ValueError("MCP_SERVER_URL must be explicitly configured.")

    parsed = urlparse(url)
    if parsed.scheme not in {"https", "http"} or not parsed.netloc:
        raise ValueError(f"Invalid MCP server URL: {url!r}")

    if not settings.is_local and parsed.scheme != "https":
        raise ValueError(
            "Non-local environments require an HTTPS MCP server URL (TLS enforced)."
        )

    return url


def _create_mcp_toolset(
    *,
    settings: Settings,
    mcp_url: str | None = None,
    tool_filter: list[str],
    headers: dict[str, str] | None = None,
    timeout: float = 30.0,
) -> McpToolset:
    """Create a fail-closed McpToolset bound to an explicit tool allowlist and auth headers."""
    if not tool_filter:
        raise ValueError("tool_filter must specify an explicit allowlist of MCP tools.")

    url = _resolve_and_validate_mcp_url(settings, mcp_url)
    if not settings.is_local and not (headers and headers.get("Authorization")):
        raise ValueError(
            "Authorization header is required for MCP connections outside local environment."
        )

    return McpToolset(
        connection_params=StreamableHTTPConnectionParams(
            url=url,
            headers=headers,
            timeout=timeout,
        ),
        tool_filter=list(tool_filter),
    )


def build_intranet_agent(
    settings: Settings,
    mcp_url: str | None = None,
    tool_filter: list[str] | None = None,
    headers: dict[str, str] | None = None,
) -> LlmAgent:
    """Build a single read-only ADK LlmAgent (defaults to READ_ONLY_TOOLS allowlist)."""
    template = load_prompt_from_yaml(Prompts.ADK_INTRANET_AGENT)
    allowed_tools = READ_ONLY_TOOLS if tool_filter is None else tool_filter
    toolset = _create_mcp_toolset(
        settings=settings,
        mcp_url=mcp_url,
        tool_filter=allowed_tools,
        headers=headers,
    )

    return LlmAgent(
        name="meridian_intranet_agent",
        model=settings.gemini_model,
        instruction=template.system_instruction,
        generate_content_config=types.GenerateContentConfig(
            temperature=template.temperature,
        ),
        tools=[toolset],
    )


def build_briefing_pipeline(
    settings: Settings,
    mcp_url: str | None = None,
    headers: dict[str, str] | None = None,
    *,
    crm_mcp_url: str | None = None,
    crm_headers: dict[str, str] | None = None,
) -> SequentialAgent:
    """Build a 2-stage SequentialAgent enforcing least privilege across 1 or 2 MCP servers.

    Stage 1 (intranet_analyst): read-only MCP toolsets (Workspace + optional Bank CRM)
        -> writes `daily_briefing` to session state.
    Stage 2 (draft_executor): restricted action MCP toolsets (Gmail draft + optional CRM note)
        -> performs only explicitly authorized human-in-the-loop actions.
    """
    analyst_prompt = load_prompt_from_yaml(Prompts.ADK_ANALYST)
    executor_prompt = load_prompt_from_yaml(Prompts.ADK_ACTION_EXECUTOR)

    analyst_toolsets: list[McpToolset] = [
        _create_mcp_toolset(
            settings=settings,
            mcp_url=mcp_url,
            tool_filter=READ_ONLY_TOOLS,
            headers=headers,
        )
    ]
    executor_toolsets: list[McpToolset] = [
        _create_mcp_toolset(
            settings=settings,
            mcp_url=mcp_url,
            tool_filter=DRAFT_ACTION_TOOLS,
            headers=headers,
        )
    ]

    resolved_crm_url = (crm_mcp_url or settings.crm_mcp_server_url or "").strip()
    if resolved_crm_url:
        effective_crm_headers = crm_headers if crm_headers is not None else headers
        analyst_toolsets.append(
            _create_mcp_toolset(
                settings=settings,
                mcp_url=resolved_crm_url,
                tool_filter=CRM_READ_ONLY_TOOLS,
                headers=effective_crm_headers,
            )
        )
        executor_toolsets.append(
            _create_mcp_toolset(
                settings=settings,
                mcp_url=resolved_crm_url,
                tool_filter=CRM_ACTION_TOOLS,
                headers=effective_crm_headers,
            )
        )

    analyst_agent = LlmAgent(
        name=ANALYST_AGENT_NAME,
        model=settings.gemini_model,
        instruction=analyst_prompt.system_instruction,
        generate_content_config=types.GenerateContentConfig(
            temperature=analyst_prompt.temperature,
        ),
        tools=analyst_toolsets,
        output_key="daily_briefing",
    )

    executor_agent = LlmAgent(
        name=EXECUTOR_AGENT_NAME,
        model=settings.gemini_model,
        instruction=executor_prompt.system_instruction,
        generate_content_config=types.GenerateContentConfig(
            temperature=executor_prompt.temperature,
        ),
        tools=executor_toolsets,
    )

    return SequentialAgent(
        name="meridian_briefing_pipeline",
        sub_agents=[analyst_agent, executor_agent],
    )


async def run_agent_workflow(
    prompt: str,
    *,
    user_id: str,
    mcp_url: str | None = None,
    headers: dict[str, str] | None = None,
    settings: Settings | None = None,
    session_service: BaseSessionService | None = None,
) -> str:
    """Run a single turn of the read-only ADK agent and return the final text."""
    if not prompt.strip():
        raise ValueError("Prompt cannot be empty.")
    if not user_id.strip():
        raise ValueError("user_id must be a verified, non-empty caller identifier.")

    active_settings = settings or get_settings()
    configure_adk_env(active_settings)
    template = load_prompt_from_yaml(Prompts.ADK_INTRANET_AGENT)

    agent = build_intranet_agent(
        settings=active_settings,
        mcp_url=mcp_url,
        headers=headers,
    )
    active_session_service = session_service or InMemorySessionService()
    runner = Runner(
        agent=agent,
        app_name=APP_NAME,
        session_service=active_session_service,
    )

    try:
        session = await active_session_service.create_session(
            app_name=APP_NAME,
            user_id=user_id,
        )
        user_message = types.Content(
            role="user",
            parts=[types.Part(text=template.render(request=prompt))],
        )

        final_chunks: list[str] = []
        async for event in runner.run_async(
            user_id=user_id,
            session_id=session.id,
            new_message=user_message,
        ):
            for call in event.get_function_calls():
                logger.info("ADK agent=%s called MCP tool=%s", event.author, call.name)

            if event.is_final_response() and event.content and event.content.parts:
                for part in event.content.parts:
                    if part.text:
                        final_chunks.append(part.text)

        return "\n".join(final_chunks).strip()
    finally:
        await runner.close()


async def run_briefing_pipeline(
    prompt: str,
    *,
    user_id: str,
    mcp_url: str | None = None,
    headers: dict[str, str] | None = None,
    crm_mcp_url: str | None = None,
    crm_headers: dict[str, str] | None = None,
    settings: Settings | None = None,
    session_service: BaseSessionService | None = None,
) -> BriefingPipelineResult:
    """Run the 2-stage SequentialAgent (read-only analyst -> restricted action executor)."""
    if not prompt.strip():
        raise ValueError("Prompt cannot be empty.")
    if not user_id.strip():
        raise ValueError("user_id must be a verified, non-empty caller identifier.")

    active_settings = settings or get_settings()
    configure_adk_env(active_settings)
    analyst_template = load_prompt_from_yaml(Prompts.ADK_ANALYST)

    pipeline = build_briefing_pipeline(
        settings=active_settings,
        mcp_url=mcp_url,
        headers=headers,
        crm_mcp_url=crm_mcp_url,
        crm_headers=crm_headers,
    )
    active_session_service = session_service or InMemorySessionService()
    runner = Runner(
        agent=pipeline,
        app_name=APP_NAME,
        session_service=active_session_service,
    )

    try:
        session = await active_session_service.create_session(
            app_name=APP_NAME,
            user_id=user_id,
        )
        user_message = types.Content(
            role="user",
            parts=[types.Part(text=analyst_template.render(request=prompt))],
        )

        briefing_chunks: list[str] = []
        action_chunks: list[str] = []
        tools_called: list[str] = []

        async for event in runner.run_async(
            user_id=user_id,
            session_id=session.id,
            new_message=user_message,
        ):
            for call in event.get_function_calls():
                if call.name:
                    tools_called.append(call.name)
                    logger.info(
                        "ADK pipeline agent=%s called tool=%s caller=%s",
                        event.author,
                        call.name,
                        user_id,
                    )

            if event.is_final_response() and event.content and event.content.parts:
                text = "\n".join(part.text for part in event.content.parts if part.text).strip()
                if not text:
                    continue
                if event.author == ANALYST_AGENT_NAME:
                    briefing_chunks.append(text)
                elif event.author == EXECUTOR_AGENT_NAME:
                    action_chunks.append(text)

        return BriefingPipelineResult(
            briefing="\n".join(briefing_chunks).strip(),
            action_summary="\n".join(action_chunks).strip(),
            tools_called=tools_called,
        )
    finally:
        await runner.close()
