from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ToolCallRequest:
    """模型请求调用工具时的结构化数据。

    用于保存一次 tool_call 的基本信息，包括调用 ID、工具名称、工具参数。
    reasoning_content 用于保存部分支持“思考”能力的模型在返回 tool_calls 时
    附带的推理过程，例如 Kimi-K2.5、DeepSeek-R1 等模型。
    """

    id: str
    name: str
    arguments: dict
    reasoning_content: str | None = None


@dataclass
class LLMResponse:
    """LLM 标准响应结构。

    统一封装模型返回的文本内容、工具调用请求、结束原因和 token 使用情况，
    便于不同模型供应商的响应在 Agent 内部使用同一套数据结构处理。
    """

    content: str | None
    tool_calls: list[ToolCallRequest]
    finish_reason: str = "stop"
    usage: dict = field(default_factory=dict)

    @property
    def has_tool_calls(self) -> bool:
        """判断当前响应中是否包含工具调用请求。"""
        return bool(self.tool_calls)


class LLMProvider(ABC):
    """LLM Provider 抽象基类。

    定义所有模型供应商适配器必须实现的统一聊天接口。具体子类负责对接
    OpenAI、Kimi、DeepSeek 等不同 API，并将供应商原始响应转换为 LLMResponse。
    """

    @abstractmethod
    async def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        model: str | None = None,
    ) -> LLMResponse:
        """发送聊天请求，并返回统一格式的 LLMResponse。"""
