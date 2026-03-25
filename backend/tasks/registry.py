from __future__ import annotations

import asyncio
import threading

from loguru import logger

from backend.core.types import TaskDefinition
from backend.core.exceptions import TaskNotFoundError
from .loader import load_all_tasks
from .validator import validate_task


class TaskRegistry:
    """Thread-safe singleton task registry with async loading."""

    _instance: TaskRegistry | None = None
    _creation_lock = threading.Lock()
    _tasks: dict[str, TaskDefinition]
    _load_lock: asyncio.Lock

    def __new__(cls) -> TaskRegistry:
        with cls._creation_lock:
            if cls._instance is None:
                instance = super().__new__(cls)
                instance._tasks = {}
                instance._load_lock = asyncio.Lock()
                cls._instance = instance
        return cls._instance

    async def load(self) -> None:
        """Load all tasks from disk into the registry."""
        async with self._load_lock:
            tasks = await load_all_tasks()
            self._tasks = {t.id: t for t in tasks}
            logger.info(f"TaskRegistry loaded {len(self._tasks)} tasks")

    def get(self, task_id: str) -> TaskDefinition:
        """Get a task by ID. Raises TaskNotFoundError if not found."""
        if task_id not in self._tasks:
            raise TaskNotFoundError(f"Task '{task_id}' not found in registry")
        return self._tasks[task_id]

    def list_all(self) -> list[TaskDefinition]:
        """Return all tasks sorted by id."""
        return sorted(self._tasks.values(), key=lambda t: t.id)

    def search(self, tags: list[str]) -> list[TaskDefinition]:
        """Filter tasks by tags (OR logic)."""
        tag_set = set(tags)
        return sorted(
            [t for t in self._tasks.values() if tag_set & set(t.tags)],
            key=lambda t: t.id,
        )

    def add_custom(self, task: TaskDefinition) -> None:
        """Add a custom task after validation."""
        validate_task(task)
        self._tasks[task.id] = task
        logger.info(f"Added custom task '{task.id}' to registry")

    @classmethod
    def reset(cls) -> None:
        """Reset the singleton for test isolation."""
        with cls._creation_lock:
            cls._instance = None
