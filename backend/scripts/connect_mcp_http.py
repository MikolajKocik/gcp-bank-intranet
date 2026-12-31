"""Connect to the Streamable HTTP MCP server and let Gemini call tools automatically."""

import asyncio
import os

from google.genai.types import GenerateContentConfig
from mcp.client.session import ClientSession
from mcp.client.streamable_http import streamable_http_client

from app.core.config import get_settings
from app.core.dependencies import get_gemini_client

MCP_PORT = int(os.getenv("MCP_PORT", "8001"))
URL = f"http://127.0.0.1:{MCP_PORT}/mcp"
DEFAULT_PROMPT = (
    "Sprawdź moje najbliższe spotkania w kalendarzu oraz ostatnie dokumenty na Google Drive "
    "i zrób krótkie podsumowanie."
)


async def run_mcp_client(prompt: str) -> str:
    if not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    client = get_gemini_client()
    if client is None:
        raise RuntimeError(
            "Gemini client is not configured. Set GEMINI_API_KEY or USE_VERTEX_AI in .env."
        )

    settings = get_settings()

    async with (
        streamable_http_client(URL) as (read, write),
        ClientSession(read, write) as session,
    ):
        await session.initialize()
        tools_result = await session.list_tools()

        print("Connected MCP tools:", [tool.name for tool in tools_result.tools])

        config = GenerateContentConfig(temperature=0, tools=[session])
        response = await client.aio.models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config=config,
        )

    return (response.text or "").strip()


if __name__ == "__main__":
    user_prompt = input("Pytanie (Enter = domyślne): ").strip() or DEFAULT_PROMPT
    answer = asyncio.run(run_mcp_client(user_prompt))
    print("\n--- Gemini response ---")
    print(answer)

