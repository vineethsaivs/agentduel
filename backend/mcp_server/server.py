"""MCP server exposing AgentDuel functionality as tools."""
from __future__ import annotations

import json
from contextlib import asynccontextmanager
from typing import AsyncIterator

from mcp.server.fastmcp import FastMCP

from backend.core.types import AgentConfig, DuelRequest
from backend.runner.duel import DuelManager
from backend.scoring.leaderboard import get_leaderboard
from backend.scoring.store import scoring_store
from backend.tasks.registry import TaskRegistry

_duel_manager: DuelManager | None = None


@asynccontextmanager
async def lifespan(server: FastMCP) -> AsyncIterator[dict]:
    """Initialize stores and registries on startup."""
    global _duel_manager
    await scoring_store.init_db()
    await TaskRegistry().load()
    _duel_manager = DuelManager()
    yield {}
    await scoring_store.close()


mcp_server = FastMCP("agentduel", lifespan=lifespan)


@mcp_server.tool()
async def list_tasks() -> str:
    """List all available browser tasks."""
    registry = TaskRegistry()
    tasks = registry.list_all()
    return json.dumps([t.model_dump() for t in tasks], default=str)


@mcp_server.tool()
async def start_duel(
    task_id: str,
    agent1_model: str = "gpt-4o",
    agent1_provider: str = "openai",
    agent2_model: str = "gpt-4o-mini",
    agent2_provider: str = "openai",
) -> str:
    """Start a duel between two AI agents on a browser task."""
    if _duel_manager is None:
        return json.dumps({"error": "Server not initialized"})

    request = DuelRequest(
        task_id=task_id,
        agent1=AgentConfig(
            agent_id="agent1",
            model_name=agent1_model,
            provider=agent1_provider,
        ),
        agent2=AgentConfig(
            agent_id="agent2",
            model_name=agent2_model,
            provider=agent2_provider,
        ),
    )
    duel_id = await _duel_manager.start_duel(request)
    status = await _duel_manager.get_status(duel_id)
    return json.dumps({"duel_id": duel_id, "status": status["status"]})


@mcp_server.tool()
async def get_duel_result(duel_id: str) -> str:
    """Get the status and result of a duel by ID."""
    if _duel_manager is None:
        return json.dumps({"error": "Server not initialized"})

    status = await _duel_manager.get_status(duel_id)
    return json.dumps(status, default=str)


@mcp_server.tool()
async def get_leaderboard_tool() -> str:
    """Get the current ELO leaderboard rankings."""
    ratings = await get_leaderboard()
    return json.dumps([r.model_dump() for r in ratings], default=str)


if __name__ == "__main__":
    mcp_server.run(transport="stdio")
