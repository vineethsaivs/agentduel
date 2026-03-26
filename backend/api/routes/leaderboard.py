from __future__ import annotations

from fastapi import APIRouter, Query

from backend.scoring.leaderboard import get_leaderboard, get_model_stats

router = APIRouter(prefix="/api/leaderboard", tags=["leaderboard"])


@router.get("/")
async def leaderboard():
    return await get_leaderboard()


@router.get("/{model_name}")
async def model_stats(model_name: str, provider: str = Query("openai")):
    return await get_model_stats(model_name, provider)
