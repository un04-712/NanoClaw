from __future__ import annotations

import os
from datetime import datetime
from typing import Any


class ContextBuilder:
    """Agent 上下文构建器。"""

    def __init__(
        self,
        workspace: str,
        identity_file: str = "identity.md",
        skills_summary: str = "",
        model_name: str = "",
    ) -> None:
        self.workspace = os.path.abspath(workspace)
        self.identity_file = identity_file
        self.skills_summary = skills_summary
        self.model_name = model_name

    def _load_identity(self) -> str:
        identity_path = os.path.join(self.workspace, self.identity_file)

        if not os.path.isfile(identity_path):
            return "你是 NanoClaw，一个务实、简洁、可靠的本地 AI 编程助手。"

        try:
            with open(identity_path, "r", encoding="utf-8") as file:
                return file.read().strip()
        except OSError:
            return "你是 NanoClaw，一个务实、简洁、可靠的本地 AI 编程助手。"

    def _memory_path(self) -> str:
        return os.path.join(self.workspace, "workspace", "memory", "MEMORY.md")

    def _load_memory(self) -> str:
        memory_path = self._memory_path()

        if not os.path.isfile(memory_path):
            return ""

        try:
            with open(memory_path, "r", encoding="utf-8") as file:
                return file.read().strip()
        except OSError:
            return ""

    def _memory_instructions(self) -> str:
        return "\n".join(
            [
                "长期记忆保存在 `workspace/memory/MEMORY.md`，会在每次对话开始时自动加载到 System Prompt。",
                "",
                "**何时更新记忆**（满足任一条件即可写入）：",
                "- 用户明确说「记住」「以后都…」「别忘了」等",
                "- 用户偏好：编码风格、回复语言、常用工具或工作流",
                "- 项目级稳定信息：目录约定、部署方式、关键联系人、反复出现的业务规则",
                "- 跨会话仍需保留、且未来对话可能用到的上下文",
                "",
                "**如何更新记忆**：",
                "1. 先用 `read_file` 读取 `workspace/memory/MEMORY.md`（文件不存在则视为空白，直接新建）",
                "2. 在现有内容基础上增删改，保持 Markdown 结构清晰（可用 `## 用户偏好`、`## 项目信息` 等小节）",
                "3. 用 `write_file` 写回完整文件，参数示例：`{\"path\": \"workspace/memory/MEMORY.md\", \"content\": \"...\"}`",
                "4. 更新后简要告知用户已记住，不要静默修改",
                "",
                "**不要写入记忆的内容**：",
                "- API Key、密码、Token 等敏感凭证",
                "- 仅当次对话有效的临时信息（如「帮我改这个函数」）",
                "- 未经验证的猜测，或用户明确说「这次不用记」的内容",
                "- 与当前任务无关、重复或过于琐碎的细节",
            ]
        )

    def build_system_prompt(self) -> str:
        identity = self._load_identity()
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M (%A)")
        memory = self._load_memory()

        sections = [
            identity,
            "",
            "## 当前环境",
            f"- 当前时间：{current_time}",
            f"- 工作区路径：{self.workspace}",
        ]

        if self.model_name:
            sections.extend(["", "## 当前模型", self.model_name])

        if memory:
            sections.extend(["", "## 长期记忆", memory])
        else:
            sections.extend(["", "## 长期记忆", "（暂无记录）"])

        sections.extend([
            "",
            "## 记忆更新指引",
            self._memory_instructions(),
        ])

        if self.skills_summary:
            sections.extend(["", "## 可用技能", self.skills_summary])

        return "\n".join(sections)

    def build_messages(
        self,
        history: list[dict[str, Any]] | None = None,
        current_message: str = "",
    ) -> list[dict[str, Any]]:
        messages: list[dict[str, Any]] = [
            {
                "role": "system",
                "content": self.build_system_prompt(),
            }
        ]

        if history:
            messages.extend(history)

        if current_message:
            messages.append(
                {
                    "role": "user",
                    "content": current_message,
                }
            )

        return messages
