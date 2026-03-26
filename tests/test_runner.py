"""Tests for the runner subsystem: judge, graph, DuelManager."""
from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, patch

import pytest
import pytest_asyncio

from backend.core.types import (
    AgentConfig,
    AgentResult,
    AgentStatus,
    DuelOutcome,
    DuelRequest,
    DuelStatus,
    TaskDefinition,
)
from backend.runner.duel import DuelManager
from backend.runner.graph import DuelState, _run_single_agent, create_duel_graph
from backend.runner.judge import judge_duel
from backend.scoring.store import ScoringStore


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _task() -> TaskDefinition:
    return TaskDefinition(
        id="test-task",
        name="Test Task",
        description="A test task",
        start_url="https://example.com",
        time_limit=60,
        success_criteria={"type": "extraction", "fields": ["price"]},
    )


def _result(
    agent_id: str = "agent",
    status: AgentStatus = AgentStatus.COMPLETED,
    time_elapsed: float = 10.0,
    result: dict | None = None,
    error: str | None = None,
) -> AgentResult:
    return AgentResult(
        agent_id=agent_id,
        status=status,
        result=result or {},
        time_elapsed=time_elapsed,
        error=error,
    )


# ---------------------------------------------------------------------------
# Judge
# ---------------------------------------------------------------------------


class TestJudge:
    def test_both_failed(self):
        outcome, reason = judge_duel(
            _result(status=AgentStatus.FAILED),
            _result(status=AgentStatus.FAILED),
            _task(),
        )
        assert outcome == DuelOutcome.BOTH_FAILED

    def test_both_timeout(self):
        outcome, reason = judge_duel(
            _result(status=AgentStatus.TIMEOUT),
            _result(status=AgentStatus.TIMEOUT),
            _task(),
        )
        assert outcome == DuelOutcome.BOTH_FAILED

    def test_agent1_wins_by_completion(self):
        outcome, reason = judge_duel(
            _result(status=AgentStatus.COMPLETED),
            _result(status=AgentStatus.FAILED),
            _task(),
        )
        assert outcome == DuelOutcome.AGENT_1_WIN
        assert "Agent 1 completed" in reason

    def test_agent2_wins_by_completion(self):
        outcome, reason = judge_duel(
            _result(status=AgentStatus.FAILED),
            _result(status=AgentStatus.COMPLETED),
            _task(),
        )
        assert outcome == DuelOutcome.AGENT_2_WIN

    def test_faster_wins(self):
        outcome, reason = judge_duel(
            _result(time_elapsed=10.0),
            _result(time_elapsed=20.0),
            _task(),
        )
        assert outcome == DuelOutcome.AGENT_1_WIN
        assert "faster" in reason

    def test_close_time_more_data_wins(self):
        outcome, reason = judge_duel(
            _result(time_elapsed=10.0, result={"price": "$999", "name": "MacBook"}),
            _result(time_elapsed=12.0, result={"price": "$999"}),
            _task(),
        )
        assert outcome == DuelOutcome.AGENT_1_WIN
        assert "more result data" in reason

    def test_draw(self):
        outcome, reason = judge_duel(
            _result(time_elapsed=10.0, result={"a": 1}),
            _result(time_elapsed=10.0, result={"a": 1}),
            _task(),
        )
        assert outcome == DuelOutcome.DRAW


# ---------------------------------------------------------------------------
# DuelState & Graph compilation
# ---------------------------------------------------------------------------


class TestDuelGraph:
    def test_duel_state_keys(self):
        state: DuelState = {
            "duel_id": "123",
            "task": {},
            "agent1_config": {},
            "agent2_config": {},
            "status": "pending",
            "agent1_result": None,
            "agent2_result": None,
            "outcome": None,
            "reason": "",
            "error": None,
            "started_at": None,
            "completed_at": None,
        }
        assert "duel_id" in state
        assert "outcome" in state

    def test_create_duel_graph_compiles(self):
        graph = create_duel_graph()
        assert graph is not None

    @pytest.mark.asyncio
    async def test_full_graph_run(self, monkeypatch):
        """Run the full graph with monkeypatched agent runner and scoring."""
        # Patch _run_single_agent to return controlled results
        async def mock_run(config, task, time_limit):
            if config.agent_id == "agent1":
                return _result(agent_id="agent1", time_elapsed=8.0, result={"data": "yes"})
            return _result(agent_id="agent2", time_elapsed=20.0, result={"data": "yes"})

        monkeypatch.setattr("backend.runner.graph._run_single_agent", mock_run)

        # Patch update_elo to avoid DB
        async def mock_update_elo(a1, a2, outcome):
            from backend.core.types import EloRating
            return (
                EloRating(model_name=a1.model_name, provider=a1.provider),
                EloRating(model_name=a2.model_name, provider=a2.provider),
            )

        monkeypatch.setattr("backend.runner.graph.update_elo", mock_update_elo)

        # Patch scoring_store.save_duel
        monkeypatch.setattr(
            "backend.runner.graph.scoring_store",
            type("FakeStore", (), {"save_duel": AsyncMock()})(),
        )

        task = _task()
        a1 = AgentConfig(agent_id="agent1", model_name="gpt-4o", provider="openai")
        a2 = AgentConfig(agent_id="agent2", model_name="claude", provider="anthropic")

        initial_state: DuelState = {
            "duel_id": "test-123",
            "task": task.model_dump(),
            "agent1_config": a1.model_dump(),
            "agent2_config": a2.model_dump(),
            "status": "pending",
            "agent1_result": None,
            "agent2_result": None,
            "outcome": None,
            "reason": "",
            "error": None,
            "started_at": None,
            "completed_at": None,
        }

        graph = create_duel_graph()
        final = await graph.ainvoke(initial_state)

        assert final["outcome"] == DuelOutcome.AGENT_1_WIN.value
        assert "faster" in final["reason"]
        assert final["status"] == DuelStatus.COMPLETED.value


# ---------------------------------------------------------------------------
# _run_single_agent fallback
# ---------------------------------------------------------------------------


class TestRunSingleAgent:
    @pytest.mark.asyncio
    async def test_import_error_fallback(self, monkeypatch):
        """When AgentRunner is not importable, returns FAILED result."""
        import backend.runner.graph as graph_mod

        # Force ImportError by hiding the wrapper module
        original = graph_mod._run_single_agent.__module__
        import importlib
        import sys

        saved = sys.modules.get("backend.agents.wrapper")
        sys.modules["backend.agents.wrapper"] = None  # type: ignore[assignment]
        try:
            # Need to reload so the import inside the function re-evaluates
            config = AgentConfig(agent_id="test", model_name="test-model", provider="test")
            task = _task()
            result = await _run_single_agent(config, task, time_limit=10)
            assert result.status == AgentStatus.FAILED
            assert "not available" in result.error
        finally:
            if saved is not None:
                sys.modules["backend.agents.wrapper"] = saved
            else:
                sys.modules.pop("backend.agents.wrapper", None)


# ---------------------------------------------------------------------------
# DuelManager
# ---------------------------------------------------------------------------


class TestDuelManager:
    @pytest_asyncio.fixture
    async def manager_with_mocks(self, monkeypatch):
        """DuelManager with mocked graph execution."""
        async def mock_run(config, task, time_limit):
            return _result(agent_id=config.agent_id, time_elapsed=5.0)

        monkeypatch.setattr("backend.runner.graph._run_single_agent", mock_run)

        async def mock_update_elo(a1, a2, outcome):
            from backend.core.types import EloRating
            return (
                EloRating(model_name=a1.model_name, provider=a1.provider),
                EloRating(model_name=a2.model_name, provider=a2.provider),
            )

        monkeypatch.setattr("backend.runner.graph.update_elo", mock_update_elo)
        monkeypatch.setattr(
            "backend.runner.graph.scoring_store",
            type("FakeStore", (), {"save_duel": AsyncMock()})(),
        )

        # Ensure task registry has a test task
        from backend.tasks.registry import TaskRegistry
        TaskRegistry.reset()
        registry = TaskRegistry()
        registry.add_custom(_task())

        yield DuelManager()

        TaskRegistry.reset()

    @pytest.mark.asyncio
    async def test_start_and_get_result(self, manager_with_mocks):
        mgr = manager_with_mocks
        request = DuelRequest(
            task_id="test-task",
            agent1=AgentConfig(agent_id="a1", model_name="gpt-4o", provider="openai"),
            agent2=AgentConfig(agent_id="a2", model_name="claude", provider="anthropic"),
        )
        duel_id = await mgr.start_duel(request)
        assert duel_id

        # Wait for completion
        for _ in range(50):
            status = await mgr.get_status(duel_id)
            if status["status"] == DuelStatus.COMPLETED.value:
                break
            await asyncio.sleep(0.05)

        result = await mgr.get_result(duel_id)
        assert result is not None
        assert result.outcome in list(DuelOutcome)

    @pytest.mark.asyncio
    async def test_stop_duel(self, manager_with_mocks, monkeypatch):
        # Make agent run slow so we can cancel
        async def slow_run(config, task, time_limit):
            await asyncio.sleep(10)
            return _result(agent_id=config.agent_id)

        monkeypatch.setattr("backend.runner.graph._run_single_agent", slow_run)

        mgr = manager_with_mocks
        request = DuelRequest(
            task_id="test-task",
            agent1=AgentConfig(agent_id="a1", model_name="gpt-4o", provider="openai"),
            agent2=AgentConfig(agent_id="a2", model_name="claude", provider="anthropic"),
        )
        duel_id = await mgr.start_duel(request)
        await asyncio.sleep(0.1)  # Let it start

        await mgr.stop_duel(duel_id)
        await asyncio.sleep(0.2)  # Let cancellation propagate

        status = await mgr.get_status(duel_id)
        assert status["status"] == DuelStatus.ERROR.value
