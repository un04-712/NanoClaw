from __future__ import annotations

import json
from typing import Any

from agent.context import ContextBuilder
from agent.memory import MemoryConsolidator
from agent.tools.registry import ToolRegistry
from providers.base import LLMProvider, ToolCallRequest
from session.manager import SessionManager


class AgentLoop:
    """Agent 主循环。

    负责把用户输入、系统上下文、历史对话、工具定义发送给 LLM Provider，
    并在模型请求调用工具时执行工具，再把工具结果回填给模型继续推理。
    同时内置简单的工具调用防爆机制，避免模型反复调用同一个工具导致死循环。
    """

    def __init__(
        self,
        provider: LLMProvider,
        tools: ToolRegistry,
        context: ContextBuilder,
        session_manager: SessionManager,
        memory_consolidator: MemoryConsolidator,
        model: str | None = None,
        max_iterations: int = 32,
        session_key: str = "cli:direct",
    ) -> None:
        """初始化 Agent 主循环依赖和内部状态。"""
        self.provider = provider
        self.tools = tools
        self.context = context
        self.session_manager = session_manager
        self.memory_consolidator = memory_consolidator
        self.session_key = session_key
        self.model = model
        self.max_iterations = max_iterations
        self._tool_call_history: list[str] = []
        self._session_history = session_manager.get_history(session_key)

    async def run(self, user_message: str) -> str:
        """运行一轮用户请求，返回最终文本结果。"""
        user_msg = {"role": "user", "content": user_message}
        self._persist_message(user_msg)

        messages = self.context.build_messages(
            history=self._session_history,
            current_message=user_message,
        )

        for iteration in range(self.max_iterations):
            print(f"系统> NanoClaw 正在思考...（第 {iteration + 1}/{self.max_iterations} 轮）")
            chat_messages = await self.memory_consolidator.maybe_consolidate(messages)
            response = await self.provider.chat(
                messages=chat_messages,
                tools=self.tools.get_definitions(),
                model=self.model,
            )

            if response.finish_reason == "error":
                return response.content or "错误：模型调用失败"

            if response.has_tool_calls:
                assistant_msg = self._build_assistant_tool_call_message(
                    content=response.content,
                    tool_calls=response.tool_calls,
                )
                messages.append(assistant_msg)
                self._persist_message(assistant_msg)

                for tool_call in response.tool_calls:
                    args_json = json.dumps(tool_call.arguments, ensure_ascii=False, sort_keys=True)
                    loop_check = self._check_tool_loop(tool_call.name, args_json)

                    if loop_check is not None:
                        if "熔断" in loop_check:
                            return loop_check

                        print(f"系统> 工具调用跳过：{tool_call.name}，原因：重复调用过多。")
                        tool_msg = self._build_tool_result_message(
                            tool_call_id=tool_call.id,
                            content=f"SYSTEM_ERROR：{loop_check}",
                        )
                        messages.append(tool_msg)
                        self._persist_message(tool_msg)
                        continue

                    print(f"系统> NanoClaw 正在调用工具：{tool_call.name}")
                    result = await self.tools.execute(tool_call.name, tool_call.arguments)
                    print(f"系统> 工具执行完成：{tool_call.name}")
                    tool_msg = self._build_tool_result_message(
                        tool_call_id=tool_call.id,
                        content=result,
                    )
                    messages.append(tool_msg)
                    self._persist_message(tool_msg)

                continue

            final_content = response.content or ""
            assistant_msg = {"role": "assistant", "content": final_content}
            messages.append(assistant_msg)
            self._persist_message(assistant_msg)
            self._save_to_history(messages)
            return final_content

        return f"超时：Agent 已达到最大迭代次数 {self.max_iterations}，仍未得到最终回答。"

    def _check_tool_loop(self, tool_name: str, tool_args_json: str) -> str | None:
        """检查工具是否重复调用过多，避免进入死循环。"""
        signature = f"{tool_name}:{tool_args_json}"
        count = self._tool_call_history.count(signature)

        if count >= 20:
            return f"熔断：工具 {tool_name} 使用相同参数重复调用过多，已终止本轮任务。"

        if count >= 10:
            return f"警告：工具 {tool_name} 使用相同参数重复调用过多，本次调用已跳过。"

        self._tool_call_history.append(signature)
        if len(self._tool_call_history) > 30:
            self._tool_call_history.pop(0)

        return None

    def _persist_message(self, message: dict[str, Any]) -> None:
        """将单条消息持久化到会话文件。"""
        if message.get("role") == "system":
            return
        self.session_manager.save_message(self.session_key, message)

    def _save_to_history(self, messages_snapshot: list[dict[str, Any]]) -> None:
        """保存本轮新增消息到会话历史。"""
        self._session_history = [
            message for message in messages_snapshot if message.get("role") != "system"
        ]

    def clear_history(self) -> None:
        """清空会话历史和工具调用窗口。"""
        self._tool_call_history.clear()
        self._session_history.clear()
        self.session_manager.clear(self.session_key)

    def _build_assistant_tool_call_message(
        self,
        content: str | None,
        tool_calls: list[ToolCallRequest],
    ) -> dict[str, Any]:
        """构建 OpenAI 格式的 assistant tool_calls 消息。"""
        assistant_msg: dict[str, Any] = {
            "role": "assistant",
            "content": content,
            "tool_calls": [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.name,
                        "arguments": json.dumps(tc.arguments, ensure_ascii=False),
                    },
                }
                for tc in tool_calls
            ],
        }

        if tool_calls and tool_calls[0].reasoning_content:
            assistant_msg["reasoning_content"] = tool_calls[0].reasoning_content

        return assistant_msg

    def _build_tool_result_message(self, tool_call_id: str, content: str) -> dict[str, Any]:
        """构建 OpenAI 格式的 tool 结果消息。"""
        return {
            "role": "tool",
            "tool_call_id": tool_call_id,
            "content": content,
        }
