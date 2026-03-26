"""Integration tests covering cross-module interactions."""
from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
import pytest_asyncio
from pydantic import ValidationError

from backend.core.types import (
    AgentConfig,
    DuelOutcome,
    DuelRequest,
    EloRating,
    TaskDefinition,
    TaskDifficulty,
)
from backend.scoring.elo import calculate_elo
from backend.scoring.store import ScoringStore
from backend.tasks.registry import TaskRegistry


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def reset_registry():
    """Reset TaskRegistry singleton before and after each test."""
    TaskRegistry.reset()
    yield
    TaskRegistry.reset()


@pytest_asyncio.fixture
async def memory_store():
    """Create an in-memory ScoringStore with initialized tables."""
    store = ScoringStore(db_path=":memory:")
    await store.init_db()
    yield store
    await store.close()


# ---------------------------------------------------------------------------
# TestTaskRegistryIntegration
# ---------------------------------------------------------------------------


class TestTaskRegistryIntegration:
    @pytest.mark.asyncio
    async def test_loads_all_yaml_tasks(self):
        registry = TaskRegistry()
        await registry.load()
        tasks = registry.list_all()
        assert len(tasks) >= 6

    @pytest.mark.asyncio
    async def test_all_tasks_have_required_fields(self):
        registry = TaskRegistry()
        await registry.load()
        for task in registry.list_all():
            assert task.id
            assert task.name
            assert task.description
            assert task.start_url
            assert task.time_limit > 0
            assert isinstance(task.difficulty, TaskDifficulty)

    @pytest.mark.asyncio
    async def test_get_by_id(self):
        registry = TaskRegistry()
        await registry.load()
        task = registry.get("find-product-price")
        assert task.id == "find-product-price"
        assert task.name == "Find Product Price"

    @pytest.mark.asyncio
    async def test_search_by_tags(self):
        registry = TaskRegistry()
        await registry.load()
        results = registry.search(["shopping"])
        assert len(results) >= 1
        assert all(any(t in task.tags for t in ["shopping"]) for task in results)


# ---------------------------------------------------------------------------
# TestAgentConfigCreation
# ---------------------------------------------------------------------------


class TestAgentConfigCreation:
    @pytest.mark.parametrize(
        "model,provider",
        [
            ("gpt-4o", "openai"),
            ("claude-sonnet-4-20250514", "anthropic"),
            ("gemini-2.5-flash", "google"),
        ],
    )
    def test_create_config(self, model: str, provider: str):
        config = AgentConfig(
            agent_id=f"test-{provider}",
            model_name=model,
            provider=provider,
        )
        assert config.model_name == model
        assert config.provider == provider
        assert config.display_name == ""

    def test_custom_display_name(self):
        config = AgentConfig(
            agent_id="custom",
            model_name="gpt-4o",
            provider="openai",
            display_name="My Custom Agent",
        )
        assert config.display_name == "My Custom Agent"


# ---------------------------------------------------------------------------
# TestDuelRequestValidation
# ---------------------------------------------------------------------------


class TestDuelRequestValidation:
    @pytest.mark.asyncio
    async def test_build_from_real_task(self):
        registry = TaskRegistry()
        await registry.load()
        task = registry.get("find-product-price")
        request = DuelRequest(
            task_id=task.id,
            agent1=AgentConfig(agent_id="a1", model_name="gpt-4o", provider="openai"),
            agent2=AgentConfig(agent_id="a2", model_name="gpt-4o-mini", provider="openai"),
        )
        assert request.task_id == "find-product-price"
        assert request.custom_task is None
        assert request.custom_url is None

    def test_custom_task_with_url(self):
        request = DuelRequest(
            task_id="custom",
            agent1=AgentConfig(agent_id="a1", model_name="gpt-4o", provider="openai"),
            agent2=AgentConfig(agent_id="a2", model_name="claude-sonnet-4-20250514", provider="anthropic"),
            custom_task="Find the homepage title",
            custom_url="https://example.com",
        )
        assert request.custom_task == "Find the homepage title"
        assert request.custom_url == "https://example.com"

    def test_missing_agents_raises(self):
        with pytest.raises(ValidationError):
            DuelRequest(task_id="test")  # type: ignore[call-arg]


# ---------------------------------------------------------------------------
# TestEloConvergence
# ---------------------------------------------------------------------------


class TestEloConvergence:
    @pytest.mark.asyncio
    async def test_repeated_wins_diverge(self, memory_store):
        """10 wins for model A: rating should climb above 1300."""
        r1 = EloRating(model_name="winner", provider="test")
        r2 = EloRating(model_name="loser", provider="test")
        for _ in range(10):
            new_r1, new_r2 = calculate_elo(r1.rating, r2.rating, DuelOutcome.AGENT_1_WIN)
            r1.rating = new_r1
            r2.rating = new_r2
        assert r1.rating > 1300
        assert r2.rating < 1100

    @pytest.mark.asyncio
    async def test_draws_stay_near_default(self, memory_store):
        """10 draws: ratings should remain close to 1200."""
        r1 = EloRating(model_name="a", provider="test")
        r2 = EloRating(model_name="b", provider="test")
        for _ in range(10):
            new_r1, new_r2 = calculate_elo(r1.rating, r2.rating, DuelOutcome.DRAW)
            r1.rating = new_r1
            r2.rating = new_r2
        assert r1.rating == pytest.approx(1200, abs=1)
        assert r2.rating == pytest.approx(1200, abs=1)

    @pytest.mark.asyncio
    async def test_symmetry_preserved(self, memory_store):
        """Total rating is preserved across multiple rounds."""
        r1 = EloRating(model_name="x", provider="test")
        r2 = EloRating(model_name="y", provider="test")
        outcomes = [
            DuelOutcome.AGENT_1_WIN,
            DuelOutcome.AGENT_2_WIN,
            DuelOutcome.DRAW,
            DuelOutcome.AGENT_1_WIN,
            DuelOutcome.AGENT_2_WIN,
        ]
        for outcome in outcomes:
            new_r1, new_r2 = calculate_elo(r1.rating, r2.rating, outcome)
            r1.rating = new_r1
            r2.rating = new_r2
        assert r1.rating + r2.rating == pytest.approx(2400, abs=0.01)


# ---------------------------------------------------------------------------
# TestAPIApp
# ---------------------------------------------------------------------------


class TestAPIApp:
    @pytest.fixture
    def client(self, memory_store):
        """Create a TestClient with patched scoring_store."""
        from fastapi.testclient import TestClient

        with patch("backend.scoring.store.scoring_store", memory_store), \
             patch("backend.api.main.scoring_store", memory_store), \
             patch("backend.api.routes.duels.scoring_store", memory_store), \
             patch("backend.scoring.leaderboard.scoring_store", memory_store):
            from backend.api.main import app
            with TestClient(app) as c:
                yield c

    def test_health(self, client):
        resp = client.get("/api/health")
        assert resp.status_code == 200

    def test_tasks_endpoint(self, client):
        resp = client.get("/api/tasks")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    def test_leaderboard_endpoint(self, client):
        resp = client.get("/api/leaderboard")
        assert resp.status_code == 200

    def test_duels_history(self, client):
        resp = client.get("/api/duels/history")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    def test_all_expected_routes_registered(self, client):
        routes = [getattr(route, "path", "") for route in client.app.routes]
        expected = ["/api/health", "/api/duels/history", "/api/duels/start"]
        for path in expected:
            assert path in routes, f"Route {path} not found"


# ---------------------------------------------------------------------------
# TestCLIArgParsing
# ---------------------------------------------------------------------------


class TestCLIArgParsing:
    def test_duel_defaults(self):
        from cli.main import _build_parser

        parser = _build_parser()
        args = parser.parse_args(["duel", "--task", "find-product-price"])
        assert args.command == "duel"
        assert args.task == "find-product-price"
        assert args.agent1 == "gpt-4o"
        assert args.agent2 == "gpt-4o-mini"
        assert args.provider1 == "openai"
        assert args.provider2 == "openai"
        assert args.timeout == 300
        assert args.headless is False

    def test_duel_custom_args(self):
        from cli.main import _build_parser

        parser = _build_parser()
        args = parser.parse_args([
            "duel", "--task", "fill-contact-form",
            "--agent1", "claude-sonnet-4-20250514", "--provider1", "anthropic",
            "--agent2", "gemini-2.5-flash", "--provider2", "google",
            "--timeout", "600", "--headless",
        ])
        assert args.agent1 == "claude-sonnet-4-20250514"
        assert args.provider1 == "anthropic"
        assert args.agent2 == "gemini-2.5-flash"
        assert args.provider2 == "google"
        assert args.timeout == 600
        assert args.headless is True

    def test_tasks_subcommand(self):
        from cli.main import _build_parser

        parser = _build_parser()
        args = parser.parse_args(["tasks"])
        assert args.command == "tasks"

    def test_leaderboard_subcommand(self):
        from cli.main import _build_parser

        parser = _build_parser()
        args = parser.parse_args(["leaderboard"])
        assert args.command == "leaderboard"

    def test_server_defaults(self):
        from cli.main import _build_parser

        parser = _build_parser()
        args = parser.parse_args(["server"])
        assert args.command == "server"
        assert args.port == 8000
        assert args.reload is False

    def test_server_custom_port(self):
        from cli.main import _build_parser

        parser = _build_parser()
        args = parser.parse_args(["server", "--port", "9000", "--reload"])
        assert args.port == 9000
        assert args.reload is True

    def test_no_subcommand(self):
        from cli.main import _build_parser

        parser = _build_parser()
        args = parser.parse_args([])
        assert args.command is None

    def test_main_is_callable(self):
        from cli.main import main

        assert callable(main)
