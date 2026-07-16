from __future__ import annotations

import random

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("poetry-server")

POEMS = [
    {
        "title": "静夜思",
        "author": "李白",
        "dynasty": "唐",
        "content": "床前明月光，疑是地上霜。举头望明月，低头思故乡。",
    },
    {
        "title": "春晓",
        "author": "孟浩然",
        "dynasty": "唐",
        "content": "春眠不觉晓，处处闻啼鸟。夜来风雨声，花落知多少。",
    },
    {
        "title": "望庐山瀑布",
        "author": "李白",
        "dynasty": "唐",
        "content": "日照香炉生紫烟，遥看瀑布挂前川。飞流直下三千尺，疑是银河落九天。",
    },
    {
        "title": "黄鹤楼送孟浩然之广陵",
        "author": "李白",
        "dynasty": "唐",
        "content": "故人西辞黄鹤楼，烟花三月下扬州。孤帆远影碧空尽，唯见长江天际流。",
    },
    {
        "title": "登鹳雀楼",
        "author": "王之涣",
        "dynasty": "唐",
        "content": "白日依山尽，黄河入海流。欲穷千里目，更上一层楼。",
    },
    {
        "title": "相思",
        "author": "王维",
        "dynasty": "唐",
        "content": "红豆生南国，春来发几枝。愿君多采撷，此物最相思。",
    },
    {
        "title": "赤壁",
        "author": "杜牧",
        "dynasty": "唐",
        "content": "折戟沉沙铁未销，自将磨洗认前朝。东风不与周郎便，铜雀春深锁二乔。",
    },
    {
        "title": "游子吟",
        "author": "孟郊",
        "dynasty": "唐",
        "content": "慈母手中线，游子身上衣。临行密密缝，意恐迟迟归。",
    },
    {
        "title": "水调歌头·明月几时有",
        "author": "苏轼",
        "dynasty": "宋",
        "content": "明月几时有，把酒问青天。不知天上宫阙，今夕是何年。",
    },
    {
        "title": "念奴娇·赤壁怀古",
        "author": "苏轼",
        "dynasty": "宋",
        "content": "大江东去，浪淘尽，千古风流人物。故垒西边，人道是，三国周郎赤壁。",
    },
    {
        "title": "如梦令·常记溪亭日暮",
        "author": "李清照",
        "dynasty": "宋",
        "content": "常记溪亭日暮，沉醉不知归路。兴尽晚回舟，误入藕花深处。",
    },
    {
        "title": "青玉案·元夕",
        "author": "辛弃疾",
        "dynasty": "宋",
        "content": "东风夜放花千树，更吹落，星如雨。宝马雕车香满路。",
    },
]


@mcp.tool()
def search_poetry(keyword: str) -> str:
    """搜索包含指定关键词的古诗词。"""
    keyword = keyword.strip()
    if not keyword:
        return "请输入有效关键词"

    matches = []
    for poem in POEMS:
        if keyword in poem["title"] or keyword in poem["content"]:
            matches.append(
                f"《{poem['title']}》—— {poem['author']}（{poem['dynasty']}）\n{poem['content']}"
            )

    if not matches:
        return "未找到包含该关键词的诗词"

    return "\n\n".join(matches)


@mcp.tool()
def random_poetry() -> str:
    """随机返回一首诗。"""
    poem = random.choice(POEMS)
    return f"《{poem['title']}》—— {poem['author']}（{poem['dynasty']}）\n{poem['content']}"


@mcp.tool()
def list_poets() -> str:
    """返回所有诗人列表（去重）。"""
    poets = sorted({poem["author"] for poem in POEMS})
    return "、".join(poets)


if __name__ == "__main__":
    mcp.run(transport="stdio")
