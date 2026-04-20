import json
import time
import logging

from mcp import ClientSession
from mcp.client.sse import sse_client

from app.config import settings

logger = logging.getLogger(__name__)


class MCPClientManager:
    """Manages connections to MCP servers and routes tool calls."""

    def __init__(self):
        self._tools: list[dict] = []
        self._tool_to_server: dict[str, str] = {}
        self._server_status: dict[str, str] = {}
        self._initialized = False

    async def initialize(self):
        """Connect to all MCP servers and cache their tool definitions."""
        for server_name, server_url in settings.MCP_SERVERS.items():
            try:
                await self._load_server_tools(server_name, server_url)
                self._server_status[server_name] = "connected"
                logger.info(f"Connected to {server_name}: {[t['name'] for t in self._tools if t['server_name'] == server_name]}")
            except Exception as e:
                self._server_status[server_name] = f"error: {str(e)}"
                logger.error(f"Failed to connect to {server_name}: {e}")
        self._initialized = True

    async def _load_server_tools(self, server_name: str, server_url: str):
        """Load tools from an MCP server via SSE."""
        async with sse_client(f"{server_url}/sse") as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                tools_result = await session.list_tools()
                for tool in tools_result.tools:
                    tool_dict = {
                        "name": tool.name,
                        "description": tool.description or "",
                        "input_schema": tool.inputSchema,
                        "server_name": server_name,
                        "server_url": server_url,
                    }
                    self._tools.append(tool_dict)
                    self._tool_to_server[tool.name] = server_url

    def get_all_tools(self) -> list[dict]:
        """Return all tools in Anthropic API format."""
        return [
            {
                "name": t["name"],
                "description": t["description"],
                "input_schema": t["input_schema"],
            }
            for t in self._tools
        ]

    def get_tool_server(self, tool_name: str) -> str | None:
        return self._tool_to_server.get(tool_name)

    def get_tool_server_name(self, tool_name: str) -> str:
        for t in self._tools:
            if t["name"] == tool_name:
                return t["server_name"]
        return "unknown"

    async def call_tool(self, tool_name: str, arguments: dict) -> dict:
        """Call a tool on the appropriate MCP server."""
        server_url = self.get_tool_server(tool_name)
        if not server_url:
            return {"error": f"Unknown tool: {tool_name}"}

        start_time = time.time()
        try:
            async with sse_client(f"{server_url}/sse") as (read_stream, write_stream):
                async with ClientSession(read_stream, write_stream) as session:
                    await session.initialize()
                    result = await session.call_tool(tool_name, arguments)

                    if result.content:
                        for content in result.content:
                            if hasattr(content, "text"):
                                try:
                                    return json.loads(content.text)
                                except json.JSONDecodeError:
                                    return {"result": content.text}
                    return {"result": "No content returned"}
        except Exception as e:
            return {"error": f"Tool call failed: {str(e)}"}

    def get_server_status(self) -> dict[str, str]:
        return dict(self._server_status)

    async def close(self):
        pass


mcp_client_manager = MCPClientManager()
