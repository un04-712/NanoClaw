from __future__ import annotations

from pathlib import Path
from uuid import uuid4

import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse

from bus.queue import InboundMessage, MessageBus, OutboundMessage
from channels.base import Channel


class WebChannel(Channel):
    def __init__(self, bus: MessageBus, host: str = "0.0.0.0", port: int = 8080) -> None:
        super().__init__(name="web", bus=bus)
        self.host = host
        self.port = port
        self._connections: dict[str, WebSocket] = {}
        self._app: FastAPI | None = None

    async def start(self) -> None:
        app = FastAPI()
        self._app = app

        @app.websocket("/ws")
        async def websocket_endpoint(websocket: WebSocket) -> None:
            await websocket.accept()
            client_id = str(uuid4())
            self._connections[client_id] = websocket
            try:
                while True:
                    data = await websocket.receive_text()
                    await self.bus.publish_inbound(
                        InboundMessage(
                            channel="web",
                            sender_id=client_id,
                            chat_id=client_id,
                            content=data,
                        )
                    )
            except WebSocketDisconnect:
                pass
            finally:
                self._connections.pop(client_id, None)

        @app.get("/")
        async def index() -> HTMLResponse:
            index_path = Path(__file__).parent / "web_ui" / "index.html"
            return HTMLResponse(index_path.read_text(encoding="utf-8"))

        config = uvicorn.Config(app, host=self.host, port=self.port, log_level="info")
        server = uvicorn.Server(config)
        await server.serve()

    async def send(self, message: OutboundMessage) -> None:
        ws = self._connections.get(message.chat_id)
        if ws is None:
            print(f"[WebChannel] 连接已断开，跳过发送：{message.chat_id}")
            return

        try:
            await ws.send_text(message.content)
        except Exception as exc:
            print(f"[WebChannel] 发送失败：{exc}")
            self._connections.pop(message.chat_id, None)

    async def stop(self) -> None:
        self._connections.clear()
        self._app = None
