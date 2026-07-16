from __future__ import annotations

import asyncio
import os
import re
import subprocess
from typing import Any

from agent.tools.base import Tool


class ExecTool(Tool):
    """Shell 命令执行工具。

    在指定 workspace 目录下执行 Shell 命令，并返回标准输出、标准错误和退出码。
    该工具带有基础危险命令拦截和 60 秒超时保护，避免常见的删除、格式化、
    权限提升、开后门、下载后立即执行等高风险操作。
    """

    def __init__(self, workspace: str = ".") -> None:
        """初始化命令执行工作目录和危险命令规则。"""
        self.workspace = os.path.abspath(workspace)
        self.deny_patterns: list[str] = [
            r"rm\s+.*-r",
            r"rm\s+-rf",
            r"rmdir\s+/s",
            r"format\s+",
            r"mkfs",
            r"shutdown",
            r"reboot",
            r"sudo\s+",
            r"\bsu\b",
            r"chmod\s+777",
            r">\s*/dev/",
            r"wget\s+.*\|\s*sh",
            r"curl\s+.*\|\s*bash",
            r"nc\s+-l",
            r"ncat\s+-l",
            r"dd\s+if=",
            r":\(\)\{.*\}",
        ]

    @property
    def name(self) -> str:
        """工具名称。"""
        return "exec_shell"

    @property
    def description(self) -> str:
        """工具说明。"""
        return "在工作区目录下执行 Shell 命令，并返回输出结果。"

    @property
    def parameters(self) -> dict:
        """OpenAI function tools 参数定义。"""
        return {
            "type": "object",
            "properties": {
                "command": {
                    "type": "string",
                    "description": "要执行的 Shell 命令。",
                }
            },
            "required": ["command"],
        }

    def _is_dangerous(self, command: str) -> str | None:
        """检查命令是否命中危险模式。"""
        for pattern in self.deny_patterns:
            if re.search(pattern, command, re.IGNORECASE):
                return f"安全拦截：检测到危险命令模式 '{pattern}'"

        return None

    async def execute(self, **kwargs: Any) -> str:
        """执行 Shell 命令并返回输出结果。"""
        command = kwargs.get("command")
        if not isinstance(command, str) or not command.strip():
            return "错误：command 必须是非空字符串"

        command = command.strip()
        dangerous_message = self._is_dangerous(command)
        if dangerous_message is not None:
            return dangerous_message

        try:
            process = await asyncio.create_subprocess_shell(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=self.workspace,
            )

            try:
                stdout_bytes, stderr_bytes = await asyncio.wait_for(
                    process.communicate(),
                    timeout=60,
                )
            except asyncio.TimeoutError:
                process.kill()
                await process.wait()
                return "命令执行超时（60秒），已终止"

            stdout = stdout_bytes.decode("utf-8", errors="replace").strip()
            stderr = stderr_bytes.decode("utf-8", errors="replace").strip()

            parts: list[str] = []
            if stdout:
                parts.append(stdout)
            if stderr:
                parts.append(f"标准错误:\n{stderr}")

            output = "\n".join(parts)
            if not output:
                output = "命令无输出"

            if len(output) > 10000:
                output = output[:10000] + "\n...(输出过长，已截断)"

            return f"{output}\n[退出码: {process.returncode}]"
        except Exception as exc:
            return f"错误：执行命令失败：{exc}"
