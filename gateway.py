from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import TYPE_CHECKING

from bus.queue import MessageBus, OutboundMessage
from channels.base import Channel

if TYPE_CHECKING:
    from agent.loop import AgentLoop


class Gateway:
    def __init__(
        self,
        bus: MessageBus,
        channels: list[Channel],
        agent_factory: Callable[[str], "AgentLoop"],
    ) -> None:
        self.bus = bus
        self.channels = channels
        self.agent_factory = agent_factory
        self._agents: dict[str, "AgentLoop"] = {}
        self._channel_map: dict[str, Channel] = {channel.name: channel for channel in channels}

    async def run(self) -> None:
        tasks = [
            *(asyncio.create_task(channel.start()) for channel in self.channels),
            asyncio.create_task(self._process_inbound()),
            asyncio.create_task(self._dispatch_outbound()),
        ]
        try:
            # 等待所有任务（通常会阻塞直到某个渠道退出）
            await asyncio.gather(*tasks)
        except asyncio.CancelledError:
            pass
        finally:
            # 取消所有未完成的任务
            for task in tasks:
                if not task.done():
                    task.cancel()
            # 等待任务取消完成（忽略 CancelledError）
            await asyncio.gather(*tasks, return_exceptions=True)
            # 关闭所有渠道
            await self.shutdown()

    async def _process_inbound(self) -> None:
        while True:
            msg = await self.bus.consume_inbound()
            session_key = f"{msg.channel}:{msg.sender_id}"

            agent = self._agents.get(session_key)
            if agent is None:
                agent = self.agent_factory(session_key)
                self._agents[session_key] = agent

            try:
                answer = await agent.run(msg.content)
                await self.bus.publish_outbound(
                    OutboundMessage(
                        channel=msg.channel,
                        chat_id=msg.chat_id,
                        content=answer,
                    )
                )
            except Exception as exc:
                await self.bus.publish_outbound(
                    OutboundMessage(
                        channel=msg.channel,
                        chat_id=msg.chat_id,
                        content=f"抱歉，处理消息时发生错误：{exc}",
                    )
                )

    async def _dispatch_outbound(self) -> None:
        while True:
            msg = await self.bus.consume_outbound()
            channel = self._channel_map.get(msg.channel)
            if channel is None:
                continue
            await channel.send(msg)

    async def shutdown(self) -> None:
        for channel in self.channels:
            await channel.stop()
        self._agents.clear()
