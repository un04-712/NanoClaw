from __future__ import annotations

import copy
from dataclasses import dataclass
from typing import Any, Callable

from agent.context import ContextBuilder
from agent.memory import MemoryConsolidator
from agent.loop import AgentLoop
from agent.tools.base import Tool
from agent.tools.registry import ToolRegistry
from providers.base import LLMProvider


class DummySessionManager:
    def get_history(self, session_key: str) -> list[dict[str, Any]]:
        return []

    def save_message(self, session_key: str, message: dict[str, Any]) -> None:
        return None

    def clear(self, session_key: str) -> None:
        return None


class SpawnSubagentTool(Tool):
    def __init__(
        self,
        provider_factory: Callable[[str | None], LLMProvider],
        tools_registry: ToolRegistry,
        workspace: str,
        current_depth: int = 0,
        max_depth: int = 2,
    ) -> None:
        self.provider_factory = provider_factory
        self.tools_registry = tools_registry
        self.workspace = workspace
        self.current_depth = current_depth
        self.max_depth = max_depth

    @property
    def name(self) -> str:
        return "spawn_subagent"

    @property
    def description(self) -> str:
        return "创建一个临时子 Agent 执行子任务并返回结果。"

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "task": {
                    "type": "string",
                    "description": "需要子 Agent 执行的任务。",
                },
                "model": {
                    "type": "string",
                    "description": "可选，子 Agent 使用的模型。",
                },
            },
            "required": ["task"],
        }

    async def execute(self, **kwargs: Any) -> str:
        task = str(kwargs.get("task", "")).strip()
        model = kwargs.get("model")
        if not task:
            return "错误：task 不能为空"

        provider = self.provider_factory(model)

        tools = ToolRegistry()
        for tool_name, tool in getattr(self.tools_registry, "_tools", {}).items():
            if tool_name == self.name:
                continue
            tools.register(copy.copy(tool))

        if self.current_depth + 1 < self.max_depth:
            tools.register(
                SpawnSubagentTool(
                    provider_factory=self.provider_factory,
                    tools_registry=self.tools_registry,
                    workspace=self.workspace,
                    current_depth=self.current_depth + 1,
                    max_depth=self.max_depth,
                )
            )

        context = ContextBuilder(
            workspace=self.workspace,
            identity_file="identity.md",
            skills_summary="",
        )
        context.build_messages = lambda history, current_message: [
            {
                "role": "system",
                "content": "你是任务专员，完成任务直接输出结果",
            },
            *history,
            {"role": "user", "content": current_message},
        ]

        agent = AgentLoop(
            provider=provider,
            tools=tools,
            context=context,
            session_manager=DummySessionManager(),
            memory_consolidator=MemoryConsolidator(provider=provider, workspace=self.workspace),
            model=model,
            max_iterations=16,
            session_key=f"subagent:{self.current_depth}",
        )
        return await agent.run(task)
