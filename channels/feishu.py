from __future__ import annotations

import asyncio
import json
from typing import Any

import lark_oapi as lark
from lark_oapi.api.im.v1 import create_message_request as im_v1

from bus.queue import InboundMessage, MessageBus, OutboundMessage
from channels.base import Channel


class FeishuChannel(Channel):
    def __init__(self, bus: MessageBus, app_id: str, app_secret: str) -> None:
        super().__init__(name="feishu", bus=bus)
        self.app_id = app_id
        self.app_secret = app_secret
        self._client: Any = None
        self._lark_api_client: Any = None
        self._loop: asyncio.AbstractEventLoop | None = None

    async def start(self) -> None:
        self._loop = asyncio.get_running_loop()

        self._lark_api_client = lark.Client.builder() \
            .app_id(self.app_id) \
            .app_secret(self.app_secret) \
            .log_level(lark.LogLevel.INFO) \
            .build()

        event_handler = lark.EventDispatcherHandler.builder("", "") \
            .register_p2_im_message_receive_v1(self._on_message) \
            .build()

        self._client = lark.ws.Client(
            self.app_id,
            self.app_secret,
            event_handler=event_handler,
            log_level=lark.LogLevel.INFO,
        )

        await asyncio.to_thread(self._client.start)

    def _on_message(self, data: Any) -> None:
        if self._loop is None:
            return

        event = data.event
        sender_id = event.sender.sender_id.open_id
        chat_id = event.message.chat_id
        message_type = event.message.message_type
        sender_type = event.sender.sender_type

        if sender_type == "app" or message_type != "text":
            return

        content = json.loads(event.message.content)
        text = content.get("text", "")

        message = InboundMessage(
            channel="feishu",
            sender_id=sender_id,
            chat_id=chat_id,
            content=text,
            raw=content,
        )
        asyncio.run_coroutine_threadsafe(
            self.bus.publish_inbound(message),
            self._loop,
        )

    async def send(self, message: OutboundMessage) -> None:
        if self._lark_api_client is None:
            return

        request = im_v1.CreateMessageRequest.builder() \
            .receive_id_type("chat_id") \
            .request_body(
                im_v1.CreateMessageRequestBody.builder()
                .receive_id(message.chat_id)
                .msg_type("text")
                .content(json.dumps({"text": message.content}))
                .build()
            ) \
            .build()
        await asyncio.to_thread(self._lark_api_client.im.v1.message.create, request)

    async def stop(self) -> None:
        self._client = None
        self._lark_api_client = None
        self._loop = None
