"""Tests for the scoring subsystem: ELO calculation, store, leaderboard."""
from __future__ import annotations

import pytest
import pytest_asyncio

from backend.core.events import event_bus
from backend.core.types import (
    AgentConfig,
    AgentResult,
    AgentStatus,
    DuelOutcome,
    DuelResult,
    EloRating,
)
from backend.scoring.elo import calculate_elo, update_elo
from backend.scoring.leaderboard import get_leaderboard, get_model_stats
from backend.scoring.store import ScoringStore, scoring_store


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest_asyncio.fixture
async def store():
    """Create an in-memory ScoringStore for testing."""
    s = ScoringStore(db_path=":memory:")
    await s.init_db()
    yield s
    await s.close()


@pytest_asyncio.fixture
async def patched_store(store, monkeypatch):
    """Patch the module-level scoring_store so update_elo / leaderboard use it."""
    monkeypatch.setattr("backend.scoring.elo.scoring_store", store)
    monkeypatch.setattr("backend.scoring.leaderboard.scoring_store", store)
    monkeypatch.setattr("backend.scoring.store.scoring_store", store)
    return store


# ---------------------------------------------------------------------------
# ELO Calculation (pure math)
# ---------------------------------------------------------------------------


class TestCalculateElo:
    def test_equal_ratings_agent1_wins(self):
        new_a, new_b = calculate_elo(1200, 1200, DuelOutcome.AGENT_1_WIN)
        assert new_a == pytest.approx(1216, abs=0.1)
        assert new_b == pytest.approx(1184, abs=0.1)

    def test_equal_ratings_agent2_wins(self):
        new_a, new_b = calculate_elo(1200, 1200, DuelOutcome.AGENT_2_WIN)
        assert new_a == pytest.approx(1184, abs=0.1)
        assert new_b == pytest.approx(1216, abs=0.1)

    def test_equal_ratings_draw(self):
        new_a, new_b = calculate_elo(1200, 1200, DuelOutcome.DRAW)
        assert new_a == pytest.approx(1200, abs=0.1)
        assert new_b == pytest.approx(1200, abs=0.1)

    def test_both_failed_unchanged(self):
        new_a, new_b = calculate_elo(1200, 1200, DuelOutcome.BOTH_FAILED)
        assert new_a == 1200
        assert new_b == 1200

    def test_upset_underdog_gains_more(self):
        # Underdog (1000) beats favorite (1400)
        new_a, new_b = calculate_elo(1000, 1400, DuelOutcome.AGENT_1_WIN)
        gain = new_a - 1000
        assert gain > 16  # More than half of K=32

    def test_custom_k_factor(self):
        new_a, new_b = calculate_elo(1200, 1200, DuelOutcome.AGENT_1_WIN, k=64)
        assert new_a == pytest.approx(1232, abs=0.1)
        assert new_b == pytest.approx(1168, abs=0.1)

    def test_symmetry(self):
        """Sum of ratings is preserved."""
        new_a, new_b = calculate_elo(1300, 1100, DuelOutcome.AGENT_1_WIN)
        assert new_a + new_b == pytest.approx(2400, abs=0.01)


# ---------------------------------------------------------------------------
# ScoringStore (:memory:)
# ---------------------------------------------------------------------------


class TestScoringStore:
    @pytest.mark.asyncio
    async def test_init_db(self, store):
        # Should not raise on double init
        await store.init_db()

    @pytest.mark.asyncio
    async def test_get_default_rating(self, store):
        rating = await store.get_rating("gpt-4o", "openai")
        assert rating.model_name == "gpt-4o"
        assert rating.provider == "openai"
        assert rating.rating == 1200.0
        assert rating.total_duels == 0

    @pytest.mark.asyncio
    async def test_save_and_get_rating(self, store):
        r = EloRating(
            model_name="gpt-4o",
            provider="openai",
            rating=1250.5,
            wins=3,
            losses=1,
            draws=0,
            total_duels=4,
        )
        await store.save_rating(r)
        got = await store.get_rating("gpt-4o", "openai")
        assert got.rating == pytest.approx(1250.5)
        assert got.wins == 3
        assert got.total_duels == 4

    @pytest.mark.asyncio
    async def test_save_duel_and_get_history(self, store):
        result = DuelResult(
            duel_id="test-duel-1",
            task_id="find-product-price",
            agent1_result=AgentResult(agent_id="gpt-4o", status=AgentStatus.COMPLETED, time_elapsed=10.0),
            agent2_result=AgentResult(agent_id="claude-sonnet", status=AgentStatus.FAILED, time_elapsed=15.0),
            outcome=DuelOutcome.AGENT_1_WIN,
            reason="Agent 1 completed",
        )
        await store.save_duel(result)
        history = await store.get_history(limit=10)
        assert len(history) == 1
        assert history[0]["duel_id"] == "test-duel-1"
        assert history[0]["outcome"] == "agent_1_win"

    @pytest.mark.asyncio
    async def test_get_all_ratings_sorted(self, store):
        await store.save_rating(EloRating(model_name="a", provider="p", rating=1100))
        await store.save_rating(EloRating(model_name="b", provider="p", rating=1300))
        await store.save_rating(EloRating(model_name="c", provider="p", rating=1200))
        ratings = await store.get_all_ratings()
        assert [r.model_name for r in ratings] == ["b", "c", "a"]

    @pytest.mark.asyncio
    async def test_get_model_history(self, store):
        for i in range(3):
            result = DuelResult(
                duel_id=f"duel-{i}",
                task_id="task1",
                agent1_result=AgentResult(agent_id="gpt-4o", status=AgentStatus.COMPLETED),
                agent2_result=AgentResult(agent_id="other", status=AgentStatus.FAILED),
                outcome=DuelOutcome.AGENT_1_WIN,
                reason="test",
            )
            await store.save_duel(result)
        history = await store.get_model_history("gpt-4o", "openai", limit=10)
        assert len(history) == 3


# ---------------------------------------------------------------------------
# update_elo integration
# ---------------------------------------------------------------------------


class TestUpdateElo:
    @pytest.mark.asyncio
    async def test_update_elo_emits_event(self, patched_store):
        events_received = []

        async def handler(data):
            events_received.append(data)

        event_bus.on("elo_updated", handler)
        try:
            a1 = AgentConfig(agent_id="gpt-4o", model_name="gpt-4o", provider="openai")
            a2 = AgentConfig(agent_id="claude", model_name="claude-sonnet", provider="anthropic")

            r1, r2 = await update_elo(a1, a2, DuelOutcome.AGENT_1_WIN)

            assert r1.wins == 1
            assert r2.losses == 1
            assert r1.total_duels == 1
            assert r2.total_duels == 1
            assert r1.rating > 1200
            assert r2.rating < 1200
            assert len(events_received) == 1
        finally:
            event_bus.off("elo_updated")

    @pytest.mark.asyncio
    async def test_update_elo_draw_counters(self, patched_store):
        a1 = AgentConfig(agent_id="a", model_name="a", provider="p")
        a2 = AgentConfig(agent_id="b", model_name="b", provider="p")

        r1, r2 = await update_elo(a1, a2, DuelOutcome.DRAW)

        assert r1.draws == 1
        assert r2.draws == 1
        assert r1.rating == pytest.approx(1200, abs=0.1)


# ---------------------------------------------------------------------------
# Leaderboard
# ---------------------------------------------------------------------------


class TestLeaderboard:
    @pytest.mark.asyncio
    async def test_empty_leaderboard(self, patched_store):
        lb = await get_leaderboard()
        assert lb == []

    @pytest.mark.asyncio
    async def test_leaderboard_sorted(self, patched_store):
        store = patched_store
        await store.save_rating(EloRating(model_name="low", provider="p", rating=1100))
        await store.save_rating(EloRating(model_name="high", provider="p", rating=1400))
        lb = await get_leaderboard()
        assert lb[0].model_name == "high"
        assert lb[1].model_name == "low"

    @pytest.mark.asyncio
    async def test_model_stats_win_rate(self, patched_store):
        store = patched_store
        await store.save_rating(
            EloRating(model_name="m", provider="p", rating=1250, wins=3, losses=1, total_duels=4)
        )
        stats = await get_model_stats("m", "p")
        assert stats["win_rate"] == pytest.approx(0.75)
        assert stats["rating"]["rating"] == pytest.approx(1250)
