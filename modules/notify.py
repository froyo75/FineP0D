import json
from fastapi import WebSocket
from typing import Literal
import asyncio

MessageType = Literal["success", "error", "warning", "info"]

_loop = None  # set at startup to notify from background threads

class ConnectionManager:
    def __init__(self):
        self._connections: set[WebSocket] = set()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections.add(websocket)

    def add(self, websocket: WebSocket) -> None:
        self._connections.add(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        self._connections.discard(websocket)

    async def broadcast(self, mode: str, message: str, msg_type: MessageType = "info") -> None:
        n = len(self._connections)
        payload = json.dumps({"mode": mode, "message": message, "type": msg_type})
        dead = set()
        for ws in self._connections:
            try:
                await ws.send_text(payload)
            except Exception:
                dead.add(ws)
        for ws in dead:
            self._connections.discard(ws)

_manager: ConnectionManager = None

def get_manager() -> ConnectionManager:
    global _manager
    if _manager is None:
        _manager = ConnectionManager()
    return _manager

def set_loop(loop):
    global _loop
    _loop = loop

def notify(mode: str, message: str, msg_type: MessageType = "info") -> None:
    """Broadcast to WebSocket clients. Works from main thread or background threads."""
    task = get_manager().broadcast(mode, message, msg_type)
    try:
        asyncio.get_running_loop().create_task(task)
    except RuntimeError:
        if _loop:
            asyncio.run_coroutine_threadsafe(task, _loop)