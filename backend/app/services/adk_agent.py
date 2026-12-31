"""Google ADK agents connected to the Bank Employee Intranet MCP server over HTTP."""

from __future__ import annotations

import asyncio
import logging
import os

from google.adk.agents import LlmAgent, SequentialAgent
from google.adk.runners import InMemoryRunner
from google.adk.tools.mcp_tool import McpToolset, StreamableHTTPConnectionParams
from google.genai import types

from app.core.config import Settings, get_settings
from app.models.schemas import BriefingPipelineResult
from app.utils.agent_utils import Prompts, load_prompt_from_yaml

logger = logging.getLogger(__name__)

APP_NAME = "meridian_bank_intranet"
DEFAULT_MCP_URL = "http://127.0.0.1:8001/mcp"
DEFAULT_PROMPT = (
    "Sprawdź moje najbliższe spotkania w kalendarzu oraz najnowsze dokumenty na Google Drive "
    "i przygotuj krótkie podsumowanie."
)

# Explicit least-privilege tool allowlists for separation of duties.
READ_ONLY_TOOLS: list[str] = [
    "list_calendar_events",
    "list_documents_from_drive",
    "list_gmail_inbox_messages",
]
DRAFT_ACTION_TOOLS: list[str] = [
    "create_gmail_draft",
]

ANALYST_AGENT_NAME = "intranet_analyst"
EXECUTOR_AGENT_NAME = "draft_executor"


def _configure_adk_env(settings: Settings) -> None:
    """Propagate Pydantic Settings into environment variables read by Google ADK."""
    if settings.use_vertex_ai and settings.gcp_project_id:
        os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "TRUE")
        os.environ.setdefault("GOOGLE_CLOUD_PROJECT", settings.gcp_project_id)
        os.environ.setdefault("GOOGLE_CLOUD_LOCATION", settings.gcp_location)
    elif settings.gemini_api_key:
        os.environ.setdefault("GOOGLE_API_KEY", settings.gemini_api_key)
        os.environ.setdefault("GEMINI_API_KEY", settings.gemini_api_key)
    else:
        raise RuntimeError(
            "Gemini credentials are not configured. Set GEMINI_API_KEY or USE_VERTEX_AI in .env."
        )


def _create_mcp_toolset(
    *,
    mcp_url: str | None = None,
    tool_filter: list[str],
    headers: dict[str, str] | None = None,
    timeout: float = 30.0,
) -> McpToolset:
    """Create a fail-closed McpToolset bound to an explicit tool allowlist."""
    if not tool_filter:
        raise ValueError("tool_filter must specify an explicit allowlist of MCP tools.")

    url = mcp_url or os.getenv("MCP_SERVER_URL", DEFAULT_MCP_URL)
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
) -> SequentialAgent:
    """Build a 2-stage SequentialAgent enforcing least privilege via separate McpToolsets.

    Stage 1 (intranet_analyst): read-only MCP tools -> writes `daily_briefing` to session state.
    Stage 2 (draft_executor): create_gmail_draft only -> creates draft if recipient was requested.
    """
    analyst_prompt = load_prompt_from_yaml(Prompts.ADK_ANALYST)
    executor_prompt = load_prompt_from_yaml(Prompts.ADK_ACTION_EXECUTOR)

    read_only_toolset = _create_mcp_toolset(
        mcp_url=mcp_url,
        tool_filter=READ_ONLY_TOOLS,
        headers=headers,
    )
    action_toolset = _create_mcp_toolset(
        mcp_url=mcp_url,
        tool_filter=DRAFT_ACTION_TOOLS,
        headers=headers,
    )

    analyst_agent = LlmAgent(
        name=ANALYST_AGENT_NAME,
        model=settings.gemini_model,
        instruction=analyst_prompt.system_instruction,
        generate_content_config=types.GenerateContentConfig(
            temperature=analyst_prompt.temperature,
        ),
        tools=[read_only_toolset],
        output_key="daily_briefing",
    )

    executor_agent = LlmAgent(
        name=EXECUTOR_AGENT_NAME,
        model=settings.gemini_model,
        instruction=executor_prompt.system_instruction,
        generate_content_config=types.GenerateContentConfig(
            temperature=executor_prompt.temperature,
        ),
        tools=[action_toolset],
    )

    return SequentialAgent(
        name="meridian_briefing_pipeline",
        sub_agents=[analyst_agent, executor_agent],
    )


async def run_agent_workflow(
    prompt: str,
    *,
    user_id: str = "employee_local",
    mcp_url: str | None = None,
) -> str:
    """Run a single turn of the read-only ADK agent and return the final text."""
    if not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    settings = get_settings()
    _configure_adk_env(settings)
    template = load_prompt_from_yaml(Prompts.ADK_INTRANET_AGENT)

    agent = build_intranet_agent(settings=settings, mcp_url=mcp_url)
    runner = InMemoryRunner(agent=agent, app_name=APP_NAME)

    try:
        session = await runner.session_service.create_session(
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
    user_id: str = "employee_local",
    mcp_url: str | None = None,
    headers: dict[str, str] | None = None,
) -> BriefingPipelineResult:
    """Run the 2-stage SequentialAgent (read-only analyst -> draft executor)."""
    if not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    settings = get_settings()
    _configure_adk_env(settings)
    analyst_template = load_prompt_from_yaml(Prompts.ADK_ANALYST)

    pipeline = build_briefing_pipeline(
        settings=settings,
        mcp_url=mcp_url,
        headers=headers,
    )
    runner = InMemoryRunner(agent=pipeline, app_name=APP_NAME)

    try:
        session = await runner.session_service.create_session(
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
                    logger.info("ADK pipeline agent=%s called tool=%s", event.author, call.name)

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


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    user_prompt = input("Polecenie dla pipeline ADK (Enter = domyślne): ").strip() or DEFAULT_PROMPT
    result = asyncio.run(run_briefing_pipeline(user_prompt))
    print("\n--- Tools called ---")
    print(result.tools_called)
    print("\n--- 1. Analyst Briefing (read-only) ---")
    print(result.briefing)
    print("\n--- 2. Action Executor (draft-only) ---")
    print(result.action_summary)
