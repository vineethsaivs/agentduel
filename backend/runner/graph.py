from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any, TypedDict

from langgraph.graph import END, StateGraph
from loguru import logger

from backend.core.events import event_bus
from backend.core.types import (
    AgentConfig,
    AgentResult,
    AgentStatus,
    DuelOutcome,
    DuelResult,
    DuelStatus,
    TaskDefinition,
)
from backend.runner.judge import judge_duel
from backend.scoring.elo import update_elo
from backend.scoring.store import scoring_store


class DuelState(TypedDict, total=False):
    duel_id: str
    task: dict[str, Any]
    agent1_config: dict[str, Any]
    agent2_config: dict[str, Any]
    status: str
    agent1_result: dict[str, Any] | None
    agent2_result: dict[str, Any] | None
    outcome: str | None
    reason: str
    error: str | None
    started_at: str | None
    completed_at: str | None


async def _run_single_agent(
    config: AgentConfig,
    task: TaskDefinition,
    time_limit: int,
) -> AgentResult:
    """Run a single agent with timeout. Lazily imports AgentRunner."""
    start = asyncio.get_event_loop().time()
    try:
        try:
            from backend.agents.wrapper import AgentRunner
        except ImportError:
            logger.warning(
                f"AgentRunner not available for {config.model_name}"
            )
            elapsed = asyncio.get_event_loop().time() - start
            return AgentResult(
                agent_id=config.agent_id,
                status=AgentStatus.FAILED,
                error="Agent module not available",
                time_elapsed=elapsed,
            )

        runner = AgentRunner(config, task.description, task.start_url)
        result = await asyncio.wait_for(runner.start(), timeout=time_limit)
        elapsed = asyncio.get_event_loop().time() - start
        result.time_elapsed = elapsed
        return result
    except asyncio.TimeoutError:
        elapsed = asyncio.get_event_loop().time() - start
        logger.warning(f"Agent {config.model_name} timed out after {elapsed:.1f}s")
        return AgentResult(
            agent_id=config.agent_id,
            status=AgentStatus.TIMEOUT,
            error=f"Timed out after {time_limit}s",
            time_elapsed=elapsed,
        )
    except asyncio.CancelledError:
        raise
    except Exception as e:
        elapsed = asyncio.get_event_loop().time() - start
        logger.error(f"Agent {config.model_name} failed: {e}")
        return AgentResult(
            agent_id=config.agent_id,
            status=AgentStatus.FAILED,
            error=str(e),
            time_elapsed=elapsed,
        )


async def init_duel(state: DuelState) -> dict[str, Any]:
    now = datetime.now(timezone.utc).isoformat()
    logger.info(f"Duel {state['duel_id']} starting")
    await event_bus.emit(
        "duel_started",
        {"duel_id": state["duel_id"], "task": state["task"]},
    )
    return {"status": DuelStatus.RUNNING.value, "started_at": now}


async def run_agents(state: DuelState) -> dict[str, Any]:
    task = TaskDefinition(**state["task"])
    agent1_config = AgentConfig(**state["agent1_config"])
    agent2_config = AgentConfig(**state["agent2_config"])
    time_limit = task.time_limit

    result1, result2 = await asyncio.gather(
        _run_single_agent(agent1_config, task, time_limit),
        _run_single_agent(agent2_config, task, time_limit),
    )

    await event_bus.emit(
        "agent_completed",
        {
            "duel_id": state["duel_id"],
            "agent1": result1.model_dump(),
            "agent2": result2.model_dump(),
        },
    )

    return {
        "agent1_result": result1.model_dump(),
        "agent2_result": result2.model_dump(),
    }


async def judge_results(state: DuelState) -> dict[str, Any]:
    agent1_result = AgentResult(**state["agent1_result"])  # type: ignore[arg-type]
    agent2_result = AgentResult(**state["agent2_result"])  # type: ignore[arg-type]
    task = TaskDefinition(**state["task"])

    outcome, reason = judge_duel(agent1_result, agent2_result, task)

    logger.info(f"Duel {state['duel_id']} judged: {outcome.value} - {reason}")
    await event_bus.emit(
        "duel_judged",
        {
            "duel_id": state["duel_id"],
            "outcome": outcome.value,
            "reason": reason,
        },
    )

    return {"outcome": outcome.value, "reason": reason}


async def update_scores(state: DuelState) -> dict[str, Any]:
    agent1_config = AgentConfig(**state["agent1_config"])
    agent2_config = AgentConfig(**state["agent2_config"])
    outcome = DuelOutcome(state["outcome"])

    await update_elo(agent1_config, agent2_config, outcome)

    # Save duel result to history
    duel_result = DuelResult(
        duel_id=state["duel_id"],
        task_id=state["task"]["id"],
        agent1_result=AgentResult(**state["agent1_result"]),  # type: ignore[arg-type]
        agent2_result=AgentResult(**state["agent2_result"]),  # type: ignore[arg-type]
        outcome=outcome,
        reason=state.get("reason", ""),
        started_at=datetime.fromisoformat(state["started_at"]),  # type: ignore[arg-type]
    )
    await scoring_store.save_duel(duel_result)

    now = datetime.now(timezone.utc).isoformat()
    logger.info(f"Duel {state['duel_id']} completed")
    await event_bus.emit(
        "duel_completed",
        {
            "duel_id": state["duel_id"],
            "outcome": state["outcome"],
            "reason": state.get("reason", ""),
        },
    )

    return {"status": DuelStatus.COMPLETED.value, "completed_at": now}


def create_duel_graph():
    """Build and compile the LangGraph duel orchestration graph."""
    graph = StateGraph(DuelState)

    graph.add_node("init", init_duel)
    graph.add_node("run", run_agents)
    graph.add_node("judge", judge_results)
    graph.add_node("score", update_scores)

    graph.set_entry_point("init")
    graph.add_edge("init", "run")
    graph.add_edge("run", "judge")
    graph.add_edge("judge", "score")
    graph.add_edge("score", END)

    return graph.compile()
