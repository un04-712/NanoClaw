from __future__ import annotations

import re
from typing import Any

import botpy
from botpy.message import C2CMessage, GroupMessage

from bus.queue import InboundMessage, MessageBus, OutboundMessage
from channels.base import Channel


class QQBotClient(botpy.Client):
    def __init__(self, channel: "QQChannel", *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._channel = channel

    async def on_group_at_message_create(self, message: GroupMessage):
        sender_id = message.author.member_openid
        chat_id = message.group_openid
        content = re.sub(r"<@!\d+>", "", message.content).strip()

        inbound = InboundMessage(
            channel="qq",
            sender_id=sender_id,
            chat_id=chat_id,
            content=content,
            raw={"msg_type": "group", "raw": message},
        )
        await self._channel.bus.publish_inbound(inbound)

    async def on_c2c_message_create(self, message: C2CMessage):
        sender_id = message.author.user_openid
        chat_id = sender_id

        inbound = InboundMessage(
            channel="qq",
            sender_id=sender_id,
            chat_id=chat_id,
            content=message.content,
            raw={"msg_type": "c2c", "raw": message},
        )
        await self._channel.bus.publish_inbound(inbound)


class QQChannel(Channel):
    def __init__(self, bus: MessageBus, app_id: str, app_secret: str) -> None:
        super().__init__(name="qq", bus=bus)
        self.app_id = app_id
        self.app_secret = app_secret
        self._bot: QQBotClient | None = None

    async def start(self) -> None:
        intents = botpy.Intents(public_messages=True)
        self._bot = QQBotClient(channel=self, intents=intents)
        async with self._bot:
            await self._bot.start(appid=self.app_id, secret=self.app_secret)

    async def send(self, message: OutboundMessage) -> None:
        if self._bot is None:
            return

        try:
            await self._bot.api.post_c2c_message(
                openid=message.chat_id,
                msg_type=0,
                msg_id="",
                content=message.content,
            )
            return
        except Exception:
            pass

        await self._bot.api.post_group_message(
            group_openid=message.chat_id,
            msg_type=0,
            msg_id="",
            content=message.content,
        )

    async def stop(self) -> None:
        self._bot = None
