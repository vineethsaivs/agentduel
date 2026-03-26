from __future__ import annotations

from fastapi import APIRouter, HTTPException

from backend.core.exceptions import TaskNotFoundError
from backend.tasks.registry import TaskRegistry

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


@router.get("/")
async def list_tasks():
    registry = TaskRegistry()
    return registry.list_all()


@router.get("/{task_id}")
async def get_task(task_id: str):
    registry = TaskRegistry()
    try:
        return registry.get(task_id)
    except TaskNotFoundError:
        raise HTTPException(status_code=404, detail=f"Task '{task_id}' not found")
