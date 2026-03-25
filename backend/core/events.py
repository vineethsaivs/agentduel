from __future__ import annotations
import asyncio
from typing import Any, Callable, Coroutine
from loguru import logger


class EventBus:
    """Async event bus for decoupled communication between components."""

    def __init__(self):
        self._handlers: dict[str, list[Callable[..., Coroutine]]] = {}

    def on(self, event: str, handler: Callable[..., Coroutine]) -> None:
        if event not in self._handlers:
            self._handlers[event] = []
        self._handlers[event].append(handler)

    async def emit(self, event: str, data: Any = None) -> None:
        if event in self._handlers:
            for handler in self._handlers[event]:
                try:
                    await handler(data)
                except Exception as e:
                    logger.error(f"Error in handler for {event}: {e}")

    def off(self, event: str, handler: Callable | None = None) -> None:
        if handler is None:
            self._handlers.pop(event, None)
        elif event in self._handlers:
            self._handlers[event] = [h for h in self._handlers[event] if h != handler]


event_bus = EventBus()
