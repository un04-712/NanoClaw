from __future__ import annotations

from datetime import datetime
from typing import Any

from agent.tools.base import Tool


class GetTimeTool(Tool):
    """获取当前日期和时间工具。

    该工具不需要任何参数，执行后返回本机当前日期和时间。适合在模型需要
    确认当前时间、生成带时间信息的内容，或进行时间相关判断时使用。
    """

    @property
    def name(self) -> str:
        """工具名称。"""
        return "get_time"

    @property
    def description(self) -> str:
        """工具说明。"""
        return "返回当前的日期和时间。"

    @property
    def parameters(self) -> dict:
        """OpenAI function tools 参数定义。"""
        return {
            "type": "object",
            "properties": {},
            "required": [],
        }

    async def execute(self, **kwargs: Any) -> str:
        """返回当前日期和时间。"""
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
