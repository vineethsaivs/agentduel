"""Tests for the FastAPI server and REST endpoints."""
from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient

from backend.scoring.store import ScoringStore
from backend.tasks.registry import TaskRegistry


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def memory_store():
    """Create an in-memory ScoringStore for testing."""
    return ScoringStore(db_path=":memory:")


@pytest.fixture
def client(memory_store):
    """Create a TestClient with patched scoring_store and reset TaskRegistry."""
    TaskRegistry.reset()
    with patch("backend.scoring.store.scoring_store", memory_store), \
         patch("backend.api.main.scoring_store", memory_store), \
         patch("backend.api.routes.duels.scoring_store", memory_store), \
         patch("backend.scoring.leaderboard.scoring_store", memory_store):
        from backend.api.main import app
        with TestClient(app) as c:
            yield c
    TaskRegistry.reset()


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------


class TestHealth:
    def test_health(self, client):
        resp = client.get("/api/health")
        assert resp.status_code == 200
        assert resp.json() == {"status": "ok"}


# ---------------------------------------------------------------------------
# Tasks
# ---------------------------------------------------------------------------


class TestTasks:
    def test_list_tasks(self, client):
        resp = client.get("/api/tasks")
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)

    def test_get_task(self, client):
        # First get the list to find a valid task_id
        resp = client.get("/api/tasks")
        tasks = resp.json()
        if tasks:
            task_id = tasks[0]["id"]
            resp = client.get(f"/api/tasks/{task_id}")
            assert resp.status_code == 200
            assert resp.json()["id"] == task_id

    def test_get_task_not_found(self, client):
        resp = client.get("/api/tasks/nonexistent-task-xyz")
        assert resp.status_code == 404


# ---------------------------------------------------------------------------
# Leaderboard
# ---------------------------------------------------------------------------


class TestLeaderboard:
    def test_leaderboard_empty(self, client):
        resp = client.get("/api/leaderboard")
        assert resp.status_code == 200
        assert resp.json() == []


# ---------------------------------------------------------------------------
# Duels
# ---------------------------------------------------------------------------


class TestDuels:
    def test_start_duel(self, client):
        known_id = "test-duel-123"
        with patch.object(
            client.app.state.duel_manager,
            "start_duel",
            new_callable=AsyncMock,
            return_value=known_id,
        ):
            resp = client.post(
                "/api/duels/start",
                json={
                    "task_id": "find-product-price",
                    "agent1": {
                        "agent_id": "a1",
                        "model_name": "gpt-4o",
                        "provider": "openai",
                    },
                    "agent2": {
                        "agent_id": "a2",
                        "model_name": "gpt-4o-mini",
                        "provider": "openai",
                    },
                },
            )
            assert resp.status_code == 201
            body = resp.json()
            assert body["duel_id"] == known_id
            assert body["status"] == "running"

    def test_get_duel_not_found(self, client):
        resp = client.get("/api/duels/nonexistent")
        assert resp.status_code == 404

    def test_duel_history(self, client):
        resp = client.get("/api/duels/history")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)
