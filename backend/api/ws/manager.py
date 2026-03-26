from __future__ import annotations

from fastapi import WebSocket
from loguru import logger


class ConnectionManager:
    """Manages WebSocket connections grouped by duel_id."""

    def __init__(self) -> None:
        self.active_connections: dict[str, list[WebSocket]] = {}

    async def connect(self, duel_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        if duel_id not in self.active_connections:
            self.active_connections[duel_id] = []
        self.active_connections[duel_id].append(websocket)
        logger.info(f"WebSocket connected for duel {duel_id}")

    def disconnect(self, duel_id: str, websocket: WebSocket) -> None:
        conns = self.active_connections.get(duel_id, [])
        if websocket in conns:
            conns.remove(websocket)
        if not conns:
            self.active_connections.pop(duel_id, None)
        logger.info(f"WebSocket disconnected for duel {duel_id}")

    async def broadcast(self, duel_id: str, message: dict) -> None:
        conns = self.active_connections.get(duel_id, [])
        dead: list[WebSocket] = []
        for ws in list(conns):
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(duel_id, ws)

    async def send_personal(self, websocket: WebSocket, message: dict) -> None:
        try:
            await websocket.send_json(message)
        except Exception:
            logger.debug("Failed to send personal message — connection likely closed")
