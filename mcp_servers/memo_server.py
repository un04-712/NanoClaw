from __future__ import annotations

import json
import os
from pathlib import Path
from time import time
from uuid import uuid4

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("memo-server")

MEMO_FILE = Path(__file__).parent / "memo_store.json"


def _load_memos() -> list[dict]:
    if not MEMO_FILE.exists():
        return []

    try:
        data = json.loads(MEMO_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _save_memos(memos: list[dict]) -> None:
    MEMO_FILE.write_text(json.dumps(memos, ensure_ascii=False, indent=2), encoding="utf-8")


@mcp.tool()
def add_memo(content: str, title: str = "") -> str:
    """新增备忘记录。"""
    content = content.strip()
    title = title.strip()
    if not content:
        return "请输入有效的备忘内容"

    memos = _load_memos()
    memo = {
        "id": str(uuid4()),
        "title": title or content[:20],
        "content": content,
        "created_at": int(time()),
    }
    memos.append(memo)
    _save_memos(memos)
    return f"已保存备忘：{memo['title']}"


@mcp.tool()
def list_memos() -> str:
    """批量列出全部备忘。"""
    memos = _load_memos()
    if not memos:
        return "暂无备忘记录"

    lines = []
    for idx, memo in enumerate(memos, start=1):
        title = memo.get("title", "未命名")
        content = memo.get("content", "")
        lines.append(f"{idx}. {title}\n{content}")
    return "\n\n".join(lines)


@mcp.tool()
def search_memo(keyword: str) -> str:
    """关键词检索匹配备忘。"""
    keyword = keyword.strip()
    if not keyword:
        return "请输入有效关键词"

    memos = _load_memos()
    matches = []
    for memo in memos:
        title = str(memo.get("title", ""))
        content = str(memo.get("content", ""))
        if keyword in title or keyword in content:
            matches.append(f"- {title}\n  {content}")

    if not matches:
        return "未找到匹配的备忘记录"

    return "\n".join(matches)


if __name__ == "__main__":
    mcp.run(transport="stdio")
