"""Google ADK agent connected to the Bank Employee Intranet MCP server over HTTP."""

from __future__ import annotations

import asyncio
import os

from google.adk.agents import LlmAgent
from google.adk.runners import InMemoryRunner
from google.adk.tools.mcp_tool import McpToolset, StreamableHTTPConnectionParams
from google.genai import types

from app.core.config import Settings, get_settings
from app.utils.agent_utils import Prompts, load_prompt_from_yaml

APP_NAME = "meridian_bank_intranet"
DEFAULT_MCP_URL = "http://127.0.0.1:8001/mcp"
DEFAULT_PROMPT = (
    "Sprawdź moje najbliższe spotkania w kalendarzu oraz najnowsze dokumenty na Google Drive "
    "i przygotuj krótkie podsumowanie."
)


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


def build_intranet_agent(
    settings: Settings,
    mcp_url: str | None = None,
    tool_filter: list[str] | None = None,
) -> LlmAgent:
    """Build an ADK LlmAgent equipped with tools from the Streamable HTTP MCP server."""
    url = mcp_url or os.getenv("MCP_SERVER_URL", DEFAULT_MCP_URL)
    template = load_prompt_from_yaml(Prompts.ADK_INTRANET_AGENT)

    toolset = McpToolset(
        connection_params=StreamableHTTPConnectionParams(
            url=url,
            timeout=30.0,
        ),
        tool_filter=tool_filter,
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


async def run_agent_workflow(
    prompt: str,
    *,
    user_id: str = "employee_local",
    mcp_url: str | None = None,
) -> str:
    """Run a single turn of the ADK agent against the MCP server and return the final text."""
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
                print(f"[ADK] calling MCP tool: {call.name}({call.args})")

            if event.is_final_response() and event.content and event.content.parts:
                for part in event.content.parts:
                    if part.text:
                        final_chunks.append(part.text)

        return "\n".join(final_chunks).strip()
    finally:
        await runner.close()


if __name__ == "__main__":
    user_prompt = input("Pytanie do agenta ADK (Enter = domyślne): ").strip() or DEFAULT_PROMPT
    answer = asyncio.run(run_agent_workflow(user_prompt))
    print("\n--- ADK Agent response ---")
    print(answer)
