from __future__ import annotations

import asyncio
from typing import Any

from ddgs import DDGS

from agent.tools.base import Tool


class WebSearchTool(Tool):
    """互联网搜索工具。

    使用 DuckDuckGo 搜索互联网并返回结构化的搜索结果。适合查询实时信息、
    最新新闻、近期文档或模型自身知识不确定的内容。DDGS 的搜索方法是同步的，
    这里通过 asyncio.to_thread 包装，避免阻塞异步 Agent 主循环。
    """

    @property
    def name(self) -> str:
        """工具名称。"""
        return "web_search"

    @property
    def description(self) -> str:
        """工具说明。"""
        return "搜索互联网获取最新信息。当你需要查询实时信息、最新新闻或不确定的知识时使用。"

    @property
    def parameters(self) -> dict:
        """OpenAI function tools 参数定义。"""
        return {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "搜索关键词。",
                },
                "max_results": {
                    "type": "integer",
                    "description": "最多返回几条搜索结果。",
                    "default": 5,
                },
            },
            "required": ["query"],
        }

    async def execute(self, **kwargs: Any) -> str:
        """执行互联网搜索并返回格式化结果。"""
        query = kwargs.get("query")
        max_results = kwargs.get("max_results", 5)

        if not isinstance(query, str) or not query.strip():
            return "搜索出错: query 必须是非空字符串"

        try:
            max_results = int(max_results)
        except (TypeError, ValueError):
            max_results = 5

        if max_results <= 0:
            max_results = 5

        try:
            results = await asyncio.to_thread(self._search, query.strip(), max_results)

            if not results:
                return "未找到相关结果"

            formatted_results: list[str] = []
            for index, item in enumerate(results, start=1):
                title = item.get("title") or "无标题"
                href = item.get("href") or item.get("url") or "无链接"
                body = item.get("body") or "无摘要"
                formatted_results.append(f"### {index}. {title}\n链接: {href}\n{body}\n")

            output = "\n".join(formatted_results)
            if len(output) > 8000:
                output = output[:8000] + "\n...(搜索结果过长，已截断)"

            return output
        except Exception as exc:
            return f"搜索出错: {exc}"

    def _search(self, query: str, max_results: int) -> list[dict[str, Any]]:
        """同步执行 DuckDuckGo 搜索。"""
        with DDGS() as ddgs:
            return list(ddgs.text(query, max_results=max_results))
