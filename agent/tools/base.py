from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class Tool(ABC):
    """工具抽象基类。

    这个类定义了所有工具的统一接口，便于上层框架以一致的方式
    发现、描述和执行工具。子类需要明确提供工具名称、说明、参数
    定义以及具体执行逻辑。
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """工具名称，用于唯一标识该工具。"""

    @property
    @abstractmethod
    def description(self) -> str:
        """工具说明，用于向模型或调用方解释工具用途。"""

    @property
    @abstractmethod
    def parameters(self) -> dict:
        """工具参数定义，格式应尽量兼容 OpenAI function tools 规范。"""

    @abstractmethod
    async def execute(self, **kwargs: Any) -> str:
        """执行工具逻辑，并返回字符串结果。"""

    def to_function_definition(self) -> dict:
        """转换为 OpenAI 工具定义格式。

        返回结构：
        {
            "type": "function",
            "function": {
                "name": ...,
                "description": ...,
                "parameters": ...
            }
        }
        """
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }
