"""
A script that run a mcp server as client and get available tools then invoke one of them manually.
"""

import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters, types
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[1]

async def run_mcp_server() -> None:
    if not ROOT.is_dir():
        raise FileNotFoundError("File directory does not exists")

    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "app.mcp_server"],
        cwd=ROOT
    )
    
    async with (
        stdio_client(params) as (read, write),
        ClientSession(read, write) as session,
    ):
        await session.initialize()
        tools_result = await session.list_tools()

        for tool in tools_result.tools:
            print(tool.name)
            print(tool.description)
            print(tool.input_schema)

        result = await session.call_tool(
            "list_calendar_events",
            arguments={"max_results": 3},
        )

        if result.is_error:
            print("Tool error:")
            for content in result.content:
                if isinstance(content, types.TextContent):
                    print(content.text)
            return

        for content in result.content:
            if isinstance(content, types.TextContent):
                print(content.text)
    
    
if __name__ == "__main__":
    asyncio.run(run_mcp_server())