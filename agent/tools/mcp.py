from __future__ import annotations

import asyncio
from typing import Any

from mcp import ClientSession, StdioServerParameters, stdio_client

from agent.tools.base import Tool


class MCPTool(Tool):
    def __init__(
        self,
        server_name: str,
        tool_name: str,
        description: str,
        parameters: dict,
        client_manager: "MCPClientManager",
    ) -> None:
        self.server_name = server_name
        self.tool_name = tool_name
        self._description = description
        self._parameters = parameters
        self.client_manager = client_manager

    @property
    def name(self) -> str:
        return f"{self.server_name}__{self.tool_name}"

    @property
    def description(self) -> str:
        return self._description

    @property
    def parameters(self) -> dict:
        return self._parameters

    async def execute(self, **kwargs: Any) -> str:
        return await self.client_manager.call_tool(self.server_name, self.tool_name, kwargs)

    def to_function_definition(self) -> dict:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }


class MCPClientManager:
    def __init__(self, mcp_config: dict):
        self._mcp_config = mcp_config or {}
        self._context_managers: dict[str, Any] = {}
        self._session_managers: dict[str, Any] = {}
        self._sessions: dict[str, ClientSession] = {}
        self._tools: list[MCPTool] = []

    async def _connect_one(self, server_name: str, server_config: dict[str, Any]) -> None:
        command = server_config.get("command")
        args = server_config.get("args", [])
        env = server_config.get("env", {})

        if not command:
            print(f"[MCP] [!] 跳过 {server_name}：缺少 command")
            return

        params = StdioServerParameters(command=command, args=args, env=env)
        ctx = stdio_client(params)
        self._context_managers[server_name] = ctx
        read, write = await ctx.__aenter__()

        session_ctx = ClientSession(read, write)
        self._session_managers[server_name] = session_ctx
        session = await session_ctx.__aenter__()
        await session.initialize()
        self._sessions[server_name] = session

        result = await session.list_tools()
        tools = getattr(result, "tools", []) or []
        for tool in tools:
            self._tools.append(
                MCPTool(
                    server_name=server_name,
                    tool_name=tool.name,
                    description=getattr(tool, "description", ""),
                    parameters=getattr(tool, "inputSchema", {}) or {},
                    client_manager=self,
                )
            )

        print(f"[MCP] 已连接服务器：{server_name}，工具数：{len(tools)}")

    async def connect_all(self, timeout: float = 30.0):
        for server_name, server_config in self._mcp_config.items():
            try:
                await asyncio.wait_for(self._connect_one(server_name, server_config), timeout=timeout)
            except Exception as exc:
                print(f"[MCP] [!] 连接失败：{server_name}，原因：{exc}")

    def get_tools(self) -> list:
        return list(self._tools)

    async def call_tool(self, server_name: str, tool_name: str, arguments: dict) -> str:
        session = self._sessions.get(server_name)
        if session is None:
            return f"[MCP] [!] 未连接服务器：{server_name}"

        try:
            result = await session.call_tool(tool_name, arguments)
            return str(result)
        except Exception as exc:
            return f"[MCP] [!] 工具调用失败：{server_name}.{tool_name}，原因：{exc}"

    async def shutdown(self):
        for server_name, session_ctx in list(self._session_managers.items()):
            try:
                await session_ctx.__aexit__(None, None, None)
            except Exception as exc:
                print(f"[MCP] [!] 关闭 session 失败：{server_name}，原因：{exc}")
        for server_name, ctx in list(self._context_managers.items()):
            try:
                await ctx.__aexit__(None, None, None)
            except Exception as exc:
                print(f"[MCP] [!] 关闭连接失败：{server_name}，原因：{exc}")
        self._session_managers.clear()
        self._context_managers.clear()
        self._sessions.clear()
        self._tools.clear()
