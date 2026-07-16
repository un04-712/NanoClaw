from __future__ import annotations

import json
import os
from datetime import datetime
from typing import Any

from providers.base import LLMProvider


class MemoryConsolidator:
    """对话历史压缩器，在 Token 超预算时将旧消息摘要并归档。"""

    _SUMMARY_PROMPT = (
        "请用 3-5 句话概括以下对话的关键信息，保留重要的事实和结论，"
        "省略过程细节和寒暄。只输出摘要，不要其他内容。"
    )
    _SUMMARY_FALLBACK = "（摘要生成失败，旧消息已丢弃）"

    def __init__(
        self,
        provider: LLMProvider,
        workspace: str,
        token_budget: int = 16000,
    ) -> None:
        self.provider = provider
        self.workspace = os.path.abspath(workspace)
        self.token_budget = token_budget

    def _history_path(self) -> str:
        return os.path.join(self.workspace, "workspace", "memory", "HISTORY.md")

    def estimate_tokens(self, messages: list[dict]) -> int:
        """估算 messages 的总 Token 数。"""
        total = 0
        for message in messages:
            total += len(json.dumps(message, ensure_ascii=False)) // 2
        return total

    async def maybe_consolidate(self, messages: list[dict]) -> list[dict]:
        """Token 超预算时压缩中间旧消息，保留 system 与最近 6 条。"""
        estimated = self.estimate_tokens(messages)
        print(
            f"系统> [记忆压缩] 估算 Token={estimated}，预算={self.token_budget}，"
            f"消息数={len(messages)}"
        )

        if estimated <= self.token_budget:
            print("系统> [记忆压缩] 未超预算，跳过压缩")
            return messages

        if len(messages) <= 7:
            print("系统> [记忆压缩] 消息过少，无法压缩中间段，跳过")
            return messages

        first_message = messages[0]
        recent_messages = messages[-6:]
        old_messages = messages[1:-6]
        if not old_messages:
            print("系统> [记忆压缩] 无中间旧消息可压缩，跳过")
            return messages

        print(f"系统> [记忆压缩] 开始压缩 {len(old_messages)} 条旧消息，保留最近 6 条")
        summary = await self._summarize(old_messages)
        self._save_to_history(summary, len(old_messages))

        compressed = [
            first_message,
            {"role": "system", "content": f"[历史摘要]: {summary}"},
            *recent_messages,
        ]
        print(
            f"系统> [记忆压缩] 完成：{len(messages)} 条 → {len(compressed)} 条，"
            f"压缩后 Token≈{self.estimate_tokens(compressed)}"
        )
        return compressed

    async def _summarize(self, messages: list[dict]) -> str:
        """调用大模型为旧消息生成摘要。"""
        print(f"系统> [记忆压缩] 正在调用模型生成摘要（{len(messages)} 条旧消息）...")
        conversation_text = self._format_messages(messages)
        request_messages = [
            {
                "role": "user",
                "content": f"{self._SUMMARY_PROMPT}\n\n{conversation_text}",
            }
        ]

        try:
            response = await self.provider.chat(messages=request_messages, tools=None)
        except Exception as exc:
            print(f"系统> [记忆压缩] 摘要请求异常：{exc}")
            return self._SUMMARY_FALLBACK

        if response.finish_reason == "error" or not response.content:
            print(f"系统> [记忆压缩] 摘要生成失败，finish_reason={response.finish_reason}")
            return self._SUMMARY_FALLBACK

        summary = response.content.strip()
        preview = summary if len(summary) <= 120 else summary[:120] + "..."
        print(f"系统> [记忆压缩] 摘要生成成功：{preview}")
        return summary

    def _format_messages(self, messages: list[dict]) -> str:
        """将消息列表格式化为可读文本。"""
        lines: list[str] = []
        for message in messages:
            role = message.get("role", "unknown")
            content = message.get("content") or ""

            if message.get("tool_calls"):
                tool_calls = json.dumps(message["tool_calls"], ensure_ascii=False)
                content = f"{content}\n[tool_calls: {tool_calls}]".strip()

            if message.get("tool_call_id"):
                lines.append(f"{role} (tool_call_id={message['tool_call_id']}): {content}")
            else:
                lines.append(f"{role}: {content}")

        return "\n".join(lines)

    def _save_to_history(self, summary: str, original_count: int) -> None:
        """将摘要追加写入 HISTORY.md。"""
        history_path = self._history_path()
        os.makedirs(os.path.dirname(history_path), exist_ok=True)

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        entry = (
            f"## {timestamp}\n"
            f"压缩了 {original_count} 条旧消息\n\n"
            f"{summary}\n\n"
            f"---\n"
        )

        with open(history_path, "a", encoding="utf-8") as file:
            file.write(entry)

        print(
            f"系统> [记忆压缩] 摘要已写入 {history_path}（压缩 {original_count} 条）"
        )
