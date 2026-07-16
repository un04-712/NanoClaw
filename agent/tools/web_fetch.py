from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlparse

import html2text
import httpx

from agent.tools.base import Tool


class WebFetchTool(Tool):
    """网页内容抓取工具。

    用于抓取指定 URL 的网页 HTML 内容，并转换为更适合模型阅读的 Markdown
    纯文本格式。该工具适合在已经知道具体网页地址时使用，通常可以配合
    web_search 工具先搜索，再抓取目标网页详情。
    """

    @property
    def name(self) -> str:
        """工具名称。"""
        return "web_fetch"

    @property
    def description(self) -> str:
        """工具说明。"""
        return "抓取指定 URL 的网页内容。当你需要阅读某个具体网页的详细内容时使用。通常配合 web_search 工具先搜索再抓取。"

    @property
    def parameters(self) -> dict:
        """OpenAI function tools 参数定义。"""
        return {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "要抓取的网页 URL，只允许 http 或 https 协议。",
                }
            },
            "required": ["url"],
        }

    async def execute(self, **kwargs: Any) -> str:
        """抓取网页并转换为 Markdown 文本。"""
        url = kwargs.get("url")
        if not isinstance(url, str) or not url.strip():
            return "错误：url 必须是非空字符串"

        url = url.strip()

        try:
            parsed_url = urlparse(url)
        except Exception as exc:
            return f"错误：URL 格式有问题：{exc}"

        if parsed_url.scheme not in {"http", "https"}:
            return "安全拦截：只允许 http/https 协议"

        if not parsed_url.netloc:
            return "错误：URL 格式有问题：缺少域名"

        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            )
        }

        try:
            async with httpx.AsyncClient(
                timeout=15,
                headers=headers,
                follow_redirects=True,
            ) as client:
                response = await client.get(url)
        except httpx.TimeoutException:
            return "抓取失败：网络请求超时"
        except httpx.RequestError as exc:
            return f"抓取失败：网络请求错误：{exc}"
        except Exception as exc:
            return f"抓取失败：{exc}"

        if response.status_code < 200 or response.status_code >= 300:
            return f"抓取失败：HTTP {response.status_code}"

        try:
            h = html2text.HTML2Text()
            h.ignore_links = False
            h.ignore_images = True
            h.body_width = 0
            text = h.handle(response.text)
        except Exception as exc:
            return f"抓取失败：HTML 转换文本失败：{exc}"

        text = re.sub(r"\n{3,}", "\n\n", text).strip()

        if len(text) > 12000:
            text = text[:12000] + "\n...(内容过长，已截断)"

        return text or "抓取成功，但网页正文为空"
