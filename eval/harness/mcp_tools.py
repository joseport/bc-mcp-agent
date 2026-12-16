"""MCP connections. The same wrapper is used for Business Central and for the fake server."""
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

EVAL_DIR = Path(__file__).resolve().parents[1]


class McpTools:
    def __init__(self, session):
        self.session = session

    async def list_tools(self):
        tools, cursor = [], None
        while True:
            page = await self.session.list_tools(cursor=cursor) if cursor else await self.session.list_tools()
            tools += [{"name": t.name, "description": t.description or "", "schema": t.input_schema}
                      for t in page.tools]
            cursor = page.next_cursor
            if not cursor:
                return tools

    async def call(self, name, arguments):
        result = await self.session.call_tool(name, arguments)
        text = "\n".join(block.text for block in result.content if getattr(block, "text", None))
        return f"Error: {text}" if result.is_error else text


@asynccontextmanager
async def unwrapped():
    """The MCP SDK wraps errors raised inside a session in exception groups."""
    try:
        yield
    except BaseExceptionGroup as group:
        error = group
        while isinstance(error, BaseExceptionGroup) and len(error.exceptions) == 1:
            error = error.exceptions[0]
        raise error


@asynccontextmanager
async def session_over(read, write):
    async with ClientSession(read, write) as session:
        await session.initialize()
        yield McpTools(session)


@asynccontextmanager
async def fake_server(variant):
    """A local stand-in with made-up tool names. It tests the harness, not Business Central."""
    server = StdioServerParameters(command=sys.executable,
                                   args=["-B", "-m", "harness.fake_server", variant],
                                   cwd=str(EVAL_DIR))
    async with unwrapped(), stdio_client(server) as (read, write):
        async with session_over(read, write) as tools:
            yield tools
