from __future__ import annotations

import asyncio

from bus.queue import InboundMessage, MessageBus, OutboundMessage
from channels.base import Channel


class CLIChannel(Channel):
    def __init__(self, bus: MessageBus) -> None:
        super().__init__(name="cli", bus=bus)
        self._response_event = asyncio.Event()
        self.tool_names: list[str] = []
        self._clear_callback = None

    async def start(self) -> None:
        while True:
            try:
                user_input = await asyncio.to_thread(input, "你> ")
            except KeyboardInterrupt:
                print("系统> 已退出。")
                break

            user_input = user_input.strip()
            if not user_input:
                continue

            if user_input == "/exit":
                print("系统> 已退出。")
                break

            if user_input == "/clear":
                if self._clear_callback is not None:
                    self._clear_callback()
                print("系统> 已清空对话历史。")
                continue

            if user_input == "/tools":
                print("系统> 可用工具：" + ", ".join(self.tool_names))
                continue

            self._response_event.clear()
            await self.bus.publish_inbound(
                InboundMessage(
                    channel="cli",
                    sender_id="local",
                    chat_id="direct",
                    content=user_input,
                )
            )
            await self._response_event.wait()

    async def send(self, message: OutboundMessage) -> None:
        print(f"🤖 {message.content}")
        self._response_event.set()
