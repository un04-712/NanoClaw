from __future__ import annotations

from agent.tools.base import Tool


class ToolRegistry:
    """工具注册表。

    负责集中管理 Tool 实例，提供工具注册、工具定义导出、工具列表查询
    以及按名称异步执行工具的能力。上层 Agent 可以通过它统一维护可用工具，
    并将工具定义转换为 OpenAI tools JSON 格式传给模型。
    """

    def __init__(self) -> None:
        """初始化工具存储容器。"""
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        """注册一个工具。

        如果同名工具已存在，会被新的工具实例覆盖。
        """
        self._tools[tool.name] = tool

    def get_definitions(self) -> list[dict]:
        """获取所有已注册工具的 OpenAI tools JSON 定义。"""
        return [tool.to_function_definition() for tool in self._tools.values()]

    async def execute(self, name: str, arguments: dict) -> str:
        """根据工具名称执行对应工具。

        找不到工具时返回错误信息；工具执行过程中抛出异常时，捕获异常并返回
        简洁的错误描述，避免异常向上层调用链扩散。
        """
        tool = self._tools.get(name)
        if tool is None:
            return f"错误：工具不存在：{name}"

        try:
            return await tool.execute(**arguments)
        except Exception as exc:
            return f"错误：工具执行失败：{name}，原因：{exc}"

    def list_tools(self) -> list[str]:
        """返回所有已注册的工具名称。"""
        return list(self._tools.keys())
