from __future__ import annotations

import os
from typing import Any

from agent.tools.base import Tool


class _WorkspaceFileTool(Tool):
    """工作区文件工具基类。

    封装公共的工作区路径解析和安全检查逻辑。所有文件系统工具都必须先把
    用户传入的相对路径拼接到 workspace，再转换为绝对路径，并确认最终路径
    仍然位于 workspace 内，避免通过 ../../ 访问工作区外部文件。
    """

    def __init__(self, workspace: str) -> None:
        """保存标准化后的工作区根目录。"""
        self.workspace = os.path.abspath(workspace)

    def _resolve_path(self, user_input_path: str) -> tuple[str | None, str | None]:
        """解析用户路径，并检查是否仍在工作区内。"""
        absolute_path = os.path.abspath(os.path.join(self.workspace, user_input_path))
        workspace_prefix = self.workspace + os.sep

        if absolute_path != self.workspace and not absolute_path.startswith(workspace_prefix):
            return None, "拦截：路径超出工作区范围"

        return absolute_path, None


class ReadFileTool(_WorkspaceFileTool):
    """读取本地文件工具。

    该工具只允许读取 workspace 内部的文件。读取结果会以字符串返回，
    当文件内容超过 16000 个字符时自动截断，避免一次性返回过大的内容。
    """

    @property
    def name(self) -> str:
        """工具名称。"""
        return "read_file"

    @property
    def description(self) -> str:
        """工具说明。"""
        return "读取工作区内指定本地文件的文本内容。"

    @property
    def parameters(self) -> dict:
        """OpenAI function tools 参数定义。"""
        return {
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "要读取的文件路径，相对于工作区根目录。",
                }
            },
            "required": ["file_path"],
        }

    async def execute(self, **kwargs: Any) -> str:
        """读取文件内容。"""
        file_path = kwargs.get("file_path")
        if not isinstance(file_path, str) or not file_path:
            return "错误：file_path 必须是非空字符串"

        absolute_path, error = self._resolve_path(file_path)
        if error is not None:
            return error

        if absolute_path is None:
            return "错误：路径解析失败"

        if not os.path.isfile(absolute_path):
            return f"错误：文件不存在或不是普通文件：{file_path}"

        try:
            with open(absolute_path, "r", encoding="utf-8") as file:
                content = file.read()
        except UnicodeDecodeError:
            return f"错误：文件不是有效的 UTF-8 文本文件：{file_path}"
        except OSError as exc:
            return f"错误：读取文件失败：{exc}"

        max_length = 16000
        if len(content) > max_length:
            return content[:max_length] + f"\n\n[内容已截断，原始长度：{len(content)} 字符]"

        return content


class WriteFileTool(_WorkspaceFileTool):
    """写入本地文件工具。

    该工具只允许写入 workspace 内部的文件。写入前会自动创建父目录，适合
    用于生成新文件或覆盖已有文件内容。
    """

    @property
    def name(self) -> str:
        """工具名称。"""
        return "write_file"

    @property
    def description(self) -> str:
        """工具说明。"""
        return "向工作区内指定文件写入文本内容，必要时自动创建父目录。"

    @property
    def parameters(self) -> dict:
        """OpenAI function tools 参数定义。"""
        return {
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "要写入的文件路径，相对于工作区根目录。",
                },
                "content": {
                    "type": "string",
                    "description": "要写入文件的文本内容。",
                },
            },
            "required": ["file_path", "content"],
        }

    async def execute(self, **kwargs: Any) -> str:
        """写入文件内容。"""
        file_path = kwargs.get("file_path")
        content = kwargs.get("content")

        if not isinstance(file_path, str) or not file_path:
            return "错误：file_path 必须是非空字符串"
        if not isinstance(content, str):
            return "错误：content 必须是字符串"

        absolute_path, error = self._resolve_path(file_path)
        if error is not None:
            return error

        if absolute_path is None:
            return "错误：路径解析失败"

        try:
            parent_dir = os.path.dirname(absolute_path)
            if parent_dir:
                os.makedirs(parent_dir, exist_ok=True)

            with open(absolute_path, "w", encoding="utf-8") as file:
                file.write(content)
        except OSError as exc:
            return f"错误：写入文件失败：{exc}"

        return f"写入成功：{file_path}"


class ListDirTool(_WorkspaceFileTool):
    """列出目录内容工具。

    该工具只允许查看 workspace 内部目录。返回结果按名称排序；目录使用 / 后缀，
    文件显示文件名和大小，便于上层 Agent 快速了解工作区结构。
    """

    @property
    def name(self) -> str:
        """工具名称。"""
        return "list_dir"

    @property
    def description(self) -> str:
        """工具说明。"""
        return "列出工作区内指定目录的内容，包含目录名和文件大小。"

    @property
    def parameters(self) -> dict:
        """OpenAI function tools 参数定义。"""
        return {
            "type": "object",
            "properties": {
                "dir_path": {
                    "type": "string",
                    "description": "要列出的目录路径，相对于工作区根目录。",
                }
            },
            "required": ["dir_path"],
        }

    async def execute(self, **kwargs: Any) -> str:
        """列出目录内容。"""
        dir_path = kwargs.get("dir_path")
        if not isinstance(dir_path, str):
            return "错误：dir_path 必须是字符串"

        absolute_path, error = self._resolve_path(dir_path)
        if error is not None:
            return error

        if absolute_path is None:
            return "错误：路径解析失败"

        if not os.path.isdir(absolute_path):
            return f"错误：目录不存在或不是目录：{dir_path}"

        try:
            names = sorted(os.listdir(absolute_path), key=str.lower)
            lines: list[str] = []

            for name in names:
                item_path = os.path.join(absolute_path, name)
                if os.path.isdir(item_path):
                    lines.append(f"{name}/")
                else:
                    size = os.path.getsize(item_path)
                    lines.append(f"{name} - {size} bytes")
        except OSError as exc:
            return f"错误：列出目录失败：{exc}"

        if not lines:
            return "目录为空"

        return "\n".join(lines)
