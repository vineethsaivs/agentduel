from __future__ import annotations

import asyncio
import uuid

from loguru import logger

from backend.core.exceptions import DuelError, TaskNotFoundError
from backend.core.types import (
    AgentResult,
    DuelOutcome,
    DuelRequest,
    DuelResult,
    DuelStatus,
)
from backend.runner.graph import DuelState, create_duel_graph
from backend.tasks.registry import TaskRegistry


class DuelManager:
    """Manages active duels and their lifecycle."""

    def __init__(self) -> None:
        self._active_duels: dict[str, asyncio.Task] = {}
        self._results: dict[str, DuelResult] = {}
        self._statuses: dict[str, DuelStatus] = {}

    async def start_duel(self, request: DuelRequest) -> str:
        """Start a new duel and return its ID."""
        duel_id = str(uuid.uuid4())

        # Load task from registry
        registry = TaskRegistry()
        try:
            task = registry.get(request.task_id)
        except TaskNotFoundError:
            raise DuelError(f"Task not found: {request.task_id}")

        initial_state: DuelState = {
            "duel_id": duel_id,
            "task": task.model_dump(),
            "agent1_config": request.agent1.model_dump(),
            "agent2_config": request.agent2.model_dump(),
            "status": DuelStatus.PENDING.value,
            "agent1_result": None,
            "agent2_result": None,
            "outcome": None,
            "reason": "",
            "error": None,
            "started_at": None,
            "completed_at": None,
        }

        self._statuses[duel_id] = DuelStatus.PENDING
        task_handle = asyncio.create_task(self._run_duel(duel_id, initial_state))
        self._active_duels[duel_id] = task_handle

        logger.info(
            f"Duel {duel_id} queued: "
            f"{request.agent1.model_name} vs {request.agent2.model_name}"
        )
        return duel_id

    async def _run_duel(self, duel_id: str, initial_state: DuelState) -> None:
        """Execute the duel graph and store the result."""
        try:
            self._statuses[duel_id] = DuelStatus.RUNNING
            graph = create_duel_graph()
            final_state = await graph.ainvoke(initial_state)

            outcome = DuelOutcome(final_state["outcome"])
            self._results[duel_id] = DuelResult(
                duel_id=duel_id,
                task_id=final_state["task"]["id"],
                agent1_result=AgentResult(**final_state["agent1_result"]),
                agent2_result=AgentResult(**final_state["agent2_result"]),
                outcome=outcome,
                reason=final_state.get("reason", ""),
            )
            self._statuses[duel_id] = DuelStatus.COMPLETED
            logger.info(f"Duel {duel_id} finished: {outcome.value}")
        except asyncio.CancelledError:
            self._statuses[duel_id] = DuelStatus.ERROR
            logger.warning(f"Duel {duel_id} was cancelled")
        except Exception as e:
            self._statuses[duel_id] = DuelStatus.ERROR
            logger.error(f"Duel {duel_id} failed: {e}")
        finally:
            self._active_duels.pop(duel_id, None)

    async def get_status(self, duel_id: str) -> dict:
        """Get the current status of a duel."""
        status = self._statuses.get(duel_id)
        if status is None:
            raise DuelError(f"Duel not found: {duel_id}")
        result = self._results.get(duel_id)
        return {
            "duel_id": duel_id,
            "status": status.value,
            "result": result.model_dump() if result else None,
        }

    async def get_result(self, duel_id: str) -> DuelResult | None:
        """Get the result of a completed duel."""
        return self._results.get(duel_id)

    async def stop_duel(self, duel_id: str) -> None:
        """Cancel a running duel."""
        task = self._active_duels.get(duel_id)
        if task is not None:
            task.cancel()
            logger.info(f"Duel {duel_id} cancellation requested")
        else:
            raise DuelError(f"No active duel found: {duel_id}")
