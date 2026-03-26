from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, Request

from backend.core.exceptions import AgentCreationError, DuelError, TaskNotFoundError
from backend.core.types import DuelRequest
from backend.runner.duel import DuelManager
from backend.scoring.store import scoring_store
from backend.api.ws.stream import DuelStreamBridge

router = APIRouter(prefix="/api/duels", tags=["duels"])


def get_duel_manager(request: Request) -> DuelManager:
    manager: DuelManager = request.app.state.duel_manager
    return manager


def get_stream_bridge(request: Request) -> DuelStreamBridge:
    bridge: DuelStreamBridge = request.app.state.stream_bridge
    return bridge


@router.get("/history")
async def get_history(limit: int = Query(50)):
    return await scoring_store.get_history(limit)


@router.post("/start", status_code=201)
async def start_duel(request: Request, duel_request: DuelRequest):
    manager = get_duel_manager(request)
    bridge = get_stream_bridge(request)
    try:
        duel_id = await manager.start_duel(duel_request)
        bridge.setup_listeners(
            duel_id,
            duel_request.agent1.agent_id,
            duel_request.agent2.agent_id,
        )
        return {"duel_id": duel_id, "status": "running"}
    except (DuelError, TaskNotFoundError) as e:
        raise HTTPException(status_code=404, detail=str(e))
    except AgentCreationError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{duel_id}")
async def get_duel(request: Request, duel_id: str):
    manager = get_duel_manager(request)
    try:
        return await manager.get_status(duel_id)
    except DuelError:
        raise HTTPException(status_code=404, detail=f"Duel '{duel_id}' not found")


@router.post("/{duel_id}/stop")
async def stop_duel(request: Request, duel_id: str):
    manager = get_duel_manager(request)
    try:
        await manager.stop_duel(duel_id)
        return {"duel_id": duel_id, "status": "stopped"}
    except DuelError:
        raise HTTPException(status_code=404, detail=f"No active duel '{duel_id}'")
