from __future__ import annotations

from backend.core.types import EloRating
from backend.scoring.store import scoring_store


async def get_leaderboard() -> list[EloRating]:
    """Return all ratings sorted by rating descending."""
    return await scoring_store.get_all_ratings()


async def get_model_stats(model_name: str, provider: str) -> dict:
    """Return rating info and recent duel history for a model."""
    rating = await scoring_store.get_rating(model_name, provider)
    history = await scoring_store.get_model_history(model_name, provider)
    win_rate = (rating.wins / rating.total_duels) if rating.total_duels > 0 else 0.0
    return {
        "rating": rating.model_dump(),
        "recent_duels": history,
        "win_rate": win_rate,
    }
