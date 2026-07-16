from __future__ import annotations

import json
from typing import Any

from openai import AsyncOpenAI

from providers.base import LLMProvider, LLMResponse, ToolCallRequest


class OpenAICompatProvider(LLMProvider):
    """OpenAI 兼容接口 Provider。

    用于对接 OpenAI SDK 以及兼容 OpenAI Chat Completions 协议的服务，
    例如硅基流动、Moonshot、DeepSeek 等。该类负责发送聊天请求，并将
    SDK 返回的消息、工具调用、usage 等信息转换成项目内部统一结构。
    """

    def __init__(self, api_key: str, base_url: str, model: str) -> None:
        """初始化 OpenAI 兼容客户端。"""
        self.model = model
        self.client = AsyncOpenAI(api_key=api_key, base_url=base_url)

    async def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        model: str | None = None,
    ) -> LLMResponse:
        """发送聊天请求，并返回统一的 LLMResponse。

        注意：只有 tools 不为空时才传 tools 和 tool_choice。部分兼容接口要求
        tool_choice 必须和 tools 同时出现，否则会直接报错。
        """
        request_kwargs: dict[str, Any] = {
            "model": model or self.model,
            "messages": messages,
        }

        if tools:
            request_kwargs["tools"] = tools
            request_kwargs["tool_choice"] = "auto"

        try:
            response = await self.client.chat.completions.create(**request_kwargs)
        except Exception as exc:
            return LLMResponse(
                content=f"错误信息：{exc}",
                tool_calls=[],
                finish_reason="error",
            )

        choice = response.choices[0]
        message = choice.message
        message_reasoning_content = getattr(message, "reasoning_content", None)

        tool_calls: list[ToolCallRequest] = []
        for tc in getattr(message, "tool_calls", None) or []:
            function = getattr(tc, "function", None)
            function_name = getattr(function, "name", "") if function is not None else ""
            raw_arguments = getattr(function, "arguments", "{}") if function is not None else "{}"

            try:
                arguments = json.loads(raw_arguments) if raw_arguments else {}
            except json.JSONDecodeError:
                arguments = {"_raw_arguments": raw_arguments}

            reasoning_content = getattr(tc, "reasoning_content", None) or message_reasoning_content

            tool_calls.append(
                ToolCallRequest(
                    id=getattr(tc, "id", ""),
                    name=function_name,
                    arguments=arguments,
                    reasoning_content=reasoning_content,
                )
            )

        usage: dict[str, Any] = {}
        if getattr(response, "usage", None) is not None:
            usage_obj = response.usage
            if hasattr(usage_obj, "model_dump"):
                usage = usage_obj.model_dump()
            else:
                usage = {
                    "prompt_tokens": getattr(usage_obj, "prompt_tokens", None),
                    "completion_tokens": getattr(usage_obj, "completion_tokens", None),
                    "total_tokens": getattr(usage_obj, "total_tokens", None),
                }

        return LLMResponse(
            content=message.content,
            tool_calls=tool_calls,
            finish_reason=choice.finish_reason or "stop",
            usage=usage,
        )
