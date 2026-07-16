from __future__ import annotations

import asyncio
import os
import sys

from agent.context import ContextBuilder
from agent.memory import MemoryConsolidator
from agent.skills import SkillsLoader
from agent.loop import AgentLoop
from agent.tools.filesystem import ListDirTool, ReadFileTool, WriteFileTool
from agent.tools.mcp import MCPClientManager
from agent.tools.time_tool import GetTimeTool
from agent.tools.shell import ExecTool
from agent.tools.web_search import WebSearchTool
from agent.tools.web_fetch import WebFetchTool
from agent.tools.registry import ToolRegistry
from bus.queue import MessageBus
from channels.cli import CLIChannel
from channels.feishu import FeishuChannel
from channels.qq import QQChannel
from channels.web import WebChannel
from config import load_config
from gateway import Gateway
from providers.openai_compat import OpenAICompatProvider
from session.manager import SessionManager


def build_agent_factory(config, tools: ToolRegistry):
    provider = OpenAICompatProvider(
        api_key=config.api_key,
        base_url=config.base_url,
        model=config.model,
    )

    skills_loader = SkillsLoader(skills_dir=os.path.join(config.workspace, "skills"))
    skills_summary = skills_loader.build_skills_summary()
    if skills_summary:
        print(f"已发现 {len(skills_loader.list_skills())} 个技能")

    context = ContextBuilder(
        workspace=config.workspace,
        identity_file=config.identity_file,
        skills_summary=skills_summary,
        model_name=config.model,
    )

    memory_consolidator = MemoryConsolidator(
        provider=provider,
        workspace=config.workspace,
    )

    print(f"当前模型：{config.model}")

    def agent_factory(session_key: str) -> AgentLoop:
        session_manager = SessionManager(
            sessions_dir=os.path.join(config.workspace, "workspace", "sessions"),
        )
        return AgentLoop(
            provider=provider,
            tools=tools,
            context=context,
            session_manager=session_manager,
            memory_consolidator=memory_consolidator,
            model=config.model,
            max_iterations=config.max_iterations,
            session_key=session_key,
        )

    return agent_factory


def build_tools(config) -> tuple[ToolRegistry, MCPClientManager]:
    tools = ToolRegistry()
    tools.register(ReadFileTool(config.workspace))
    tools.register(WriteFileTool(config.workspace))
    tools.register(ListDirTool(config.workspace))
    tools.register(GetTimeTool())
    tools.register(ExecTool(config.workspace))
    tools.register(WebSearchTool())
    tools.register(WebFetchTool())

    mcp_manager = MCPClientManager({name: {
        "command": cfg.command,
        "args": cfg.args,
        "env": cfg.env,
    } for name, cfg in config.mcp_servers.items()})
    return tools, mcp_manager


async def async_main() -> None:
    print("=" * 40)
    print("NanoClaw - 本地 AI 编程助手")
    print("=" * 40)

    config = load_config()
    if not config.api_key:
        print("错误：未配置 API Key。请在 config.json 中填写 api_key,或设置环境变量 NANOCLAW_API_KEY。")
        sys.exit(1)

    bus = MessageBus()
    tools, mcp_manager = build_tools(config)
    await mcp_manager.connect_all()
    for tool in mcp_manager.get_tools():
        tools.register(tool)

    agent_factory = build_agent_factory(config, tools)

    cli_channel = CLIChannel(bus)
    cli_channel.tool_names = tools.list_tools()
    cli_channel._clear_callback = lambda: None

    channels = [cli_channel]

    if config.feishu.app_id and config.feishu.app_secret:
        channels.append(FeishuChannel(bus, config.feishu.app_id, config.feishu.app_secret))

    if config.qq.app_id and config.qq.app_secret:
        channels.append(QQChannel(bus, config.qq.app_id, config.qq.app_secret))

    if config.web:
        channels.append(WebChannel(bus, host=config.web.host, port=config.web.port))

    gateway = Gateway(bus=bus, channels=channels, agent_factory=agent_factory)

    try:
        await gateway.run()
    except KeyboardInterrupt:
        pass
    finally:
        await mcp_manager.shutdown()


def main() -> None:
    try:
        asyncio.run(async_main())
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
