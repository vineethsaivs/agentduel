from __future__ import annotations

from typing import Any, Callable

from loguru import logger

from backend.core.events import event_bus
from backend.api.ws.manager import ConnectionManager


class DuelStreamBridge:
    """Bridges EventBus events to WebSocket clients for live duel streaming."""

    def __init__(self, manager: ConnectionManager) -> None:
        self._manager = manager
        self._handlers: dict[str, list[tuple[str, Callable]]] = {}
        self._agent_to_duel: dict[str, str] = {}

    def setup_listeners(self, duel_id: str, agent1_id: str, agent2_id: str) -> None:
        self._agent_to_duel[agent1_id] = duel_id
        self._agent_to_duel[agent2_id] = duel_id
        self._handlers[duel_id] = []

        async def on_duel_started(data: Any) -> None:
            if data and data.get("duel_id") == duel_id:
                await self._manager.broadcast(duel_id, {"type": "duel_started", "data": data})

        async def on_agent_step(data: Any) -> None:
            agent_id: str | None = data.get("agent_id") if data else None
            if agent_id is None:
                return
            target = self._agent_to_duel.get(agent_id)
            if target:
                await self._manager.broadcast(target, {"type": "screenshot", "data": data})

        async def on_agent_done(data: Any) -> None:
            agent_id: str | None = data.get("agent_id") if data else None
            if agent_id is None:
                return
            target = self._agent_to_duel.get(agent_id)
            if target:
                await self._manager.broadcast(target, {"type": "agent_complete", "data": data})

        async def on_agent_error(data: Any) -> None:
            agent_id: str | None = data.get("agent_id") if data else None
            if agent_id is None:
                return
            target = self._agent_to_duel.get(agent_id)
            if target:
                await self._manager.broadcast(target, {"type": "error", "data": data})

        async def on_agent_completed(data: Any) -> None:
            if data and data.get("duel_id") == duel_id:
                await self._manager.broadcast(duel_id, {"type": "agent_completed", "data": data})

        async def on_duel_judged(data: Any) -> None:
            if data and data.get("duel_id") == duel_id:
                await self._manager.broadcast(duel_id, {"type": "duel_judged", "data": data})

        async def on_duel_completed(data: Any) -> None:
            if data and data.get("duel_id") == duel_id:
                await self._manager.broadcast(duel_id, {"type": "duel_completed", "data": data})
                self.cleanup(duel_id)

        async def on_elo_updated(data: Any) -> None:
            await self._manager.broadcast(duel_id, {"type": "elo_update", "data": data})

        handlers = [
            ("duel_started", on_duel_started),
            ("agent:step", on_agent_step),
            ("agent:done", on_agent_done),
            ("agent:error", on_agent_error),
            ("agent_completed", on_agent_completed),
            ("duel_judged", on_duel_judged),
            ("duel_completed", on_duel_completed),
            ("elo_updated", on_elo_updated),
        ]

        for event_name, handler in handlers:
            event_bus.on(event_name, handler)
            self._handlers[duel_id].append((event_name, handler))

        logger.info(f"Stream listeners set up for duel {duel_id}")

    def cleanup(self, duel_id: str) -> None:
        handlers = self._handlers.pop(duel_id, [])
        for event_name, handler in handlers:
            event_bus.off(event_name, handler)

        agents_to_remove = [
            aid for aid, did in self._agent_to_duel.items() if did == duel_id
        ]
        for aid in agents_to_remove:
            self._agent_to_duel.pop(aid, None)

        logger.info(f"Stream listeners cleaned up for duel {duel_id}")
