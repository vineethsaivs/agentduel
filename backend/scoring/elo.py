from __future__ import annotations

from loguru import logger

from backend.core.events import event_bus
from backend.core.types import AgentConfig, DuelOutcome, EloRating
from backend.scoring.store import scoring_store


def calculate_elo(
    rating_a: float,
    rating_b: float,
    outcome: DuelOutcome,
    k: float = 32,
) -> tuple[float, float]:
    """Calculate new ELO ratings after a duel.

    Returns (new_rating_a, new_rating_b).
    """
    if outcome == DuelOutcome.BOTH_FAILED:
        return rating_a, rating_b

    expected_a = 1.0 / (1.0 + 10 ** ((rating_b - rating_a) / 400))
    expected_b = 1.0 / (1.0 + 10 ** ((rating_a - rating_b) / 400))

    if outcome == DuelOutcome.AGENT_1_WIN:
        score_a, score_b = 1.0, 0.0
    elif outcome == DuelOutcome.AGENT_2_WIN:
        score_a, score_b = 0.0, 1.0
    else:  # DRAW
        score_a, score_b = 0.5, 0.5

    new_a = rating_a + k * (score_a - expected_a)
    new_b = rating_b + k * (score_b - expected_b)

    return new_a, new_b


async def update_elo(
    agent1_config: AgentConfig,
    agent2_config: AgentConfig,
    outcome: DuelOutcome,
) -> tuple[EloRating, EloRating]:
    """Fetch ratings, calculate new ELO, update counters, save, and emit event."""
    rating1 = await scoring_store.get_rating(
        agent1_config.model_name, agent1_config.provider
    )
    rating2 = await scoring_store.get_rating(
        agent2_config.model_name, agent2_config.provider
    )

    new_r1, new_r2 = calculate_elo(rating1.rating, rating2.rating, outcome)

    rating1.rating = new_r1
    rating2.rating = new_r2
    rating1.total_duels += 1
    rating2.total_duels += 1

    if outcome == DuelOutcome.AGENT_1_WIN:
        rating1.wins += 1
        rating2.losses += 1
    elif outcome == DuelOutcome.AGENT_2_WIN:
        rating1.losses += 1
        rating2.wins += 1
    elif outcome == DuelOutcome.DRAW:
        rating1.draws += 1
        rating2.draws += 1
    else:  # BOTH_FAILED
        rating1.draws += 1
        rating2.draws += 1

    await scoring_store.save_rating(rating1)
    await scoring_store.save_rating(rating2)

    logger.info(
        f"ELO updated: {agent1_config.model_name}={new_r1:.1f}, "
        f"{agent2_config.model_name}={new_r2:.1f} ({outcome.value})"
    )

    await event_bus.emit(
        "elo_updated",
        {"rating1": rating1.model_dump(), "rating2": rating2.model_dump()},
    )

    return rating1, rating2
