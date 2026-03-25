from __future__ import annotations

import asyncio
from pathlib import Path

import yaml
from loguru import logger

from backend.core.types import TaskDefinition
from backend.core.exceptions import TaskNotFoundError, TaskValidationError
from .validator import validate_task

TASKS_DIR = Path(__file__).resolve().parent.parent.parent / "tasks"


def _read_yaml(path: Path) -> str:
    return path.read_text(encoding="utf-8")


async def load_task(task_id: str) -> TaskDefinition:
    """Load a single task by ID from the tasks directory."""
    task_path = TASKS_DIR / f"{task_id}.yaml"
    if not task_path.exists():
        raise TaskNotFoundError(f"Task file not found: {task_path}")

    try:
        raw = await asyncio.to_thread(_read_yaml, task_path)
        data = yaml.safe_load(raw)
        task = TaskDefinition(**data)
        validate_task(task)
        return task
    except TaskValidationError:
        raise
    except TaskNotFoundError:
        raise
    except Exception as e:
        raise TaskValidationError(f"Failed to load task '{task_id}': {e}") from e


async def load_all_tasks() -> list[TaskDefinition]:
    """Load all YAML task files from the tasks directory."""
    yaml_files = sorted(TASKS_DIR.glob("*.yaml"))
    if not yaml_files:
        logger.warning(f"No YAML task files found in {TASKS_DIR}")
        return []

    task_ids = [f.stem for f in yaml_files]

    async def _safe_load(task_id: str) -> TaskDefinition | None:
        try:
            return await load_task(task_id)
        except Exception as e:
            logger.warning(f"Skipping task '{task_id}': {e}")
            return None

    results = await asyncio.gather(*[_safe_load(tid) for tid in task_ids])
    tasks = [t for t in results if t is not None]
    tasks.sort(key=lambda t: t.id)
    logger.info(f"Loaded {len(tasks)} tasks from {TASKS_DIR}")
    return tasks
