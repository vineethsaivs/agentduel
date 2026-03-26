from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from backend.core.types import AgentConfig, AgentResult, AgentStatus
from backend.core.exceptions import ProviderNotConfiguredError
from backend.agents.factory import get_llm, get_available_providers, get_display_name
from backend.agents.callbacks import AgentEventEmitter
from backend.agents.wrapper import AgentRunner


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def clear_api_keys(monkeypatch):
    """Clear all API keys and set headless mode for every test."""
    from backend.config.settings import settings

    monkeypatch.setattr(settings, "openai_api_key", "")
    monkeypatch.setattr(settings, "anthropic_api_key", "")
    monkeypatch.setattr(settings, "google_api_key", "")
    monkeypatch.setattr(settings, "browser_headless", True)


def _make_config(agent_id: str = "agent-1", model: str = "gpt-4o", provider: str = "openai"):
    return AgentConfig(agent_id=agent_id, model_name=model, provider=provider)


# ---------------------------------------------------------------------------
# Factory tests
# ---------------------------------------------------------------------------


def test_get_llm_openai(monkeypatch):
    from backend.config.settings import settings
    import backend.agents.factory as factory_mod

    monkeypatch.setattr(settings, "openai_api_key", "sk-test-key")

    mock_cls = MagicMock()
    original = factory_mod._PROVIDER_CONFIG["openai"]
    monkeypatch.setitem(factory_mod._PROVIDER_CONFIG, "openai", (original[0], mock_cls, original[2]))

    llm = get_llm("gpt-4o", "openai")
    mock_cls.assert_called_once_with(model="gpt-4o", api_key="sk-test-key")
    assert llm is mock_cls.return_value


def test_get_llm_anthropic(monkeypatch):
    from backend.config.settings import settings
    import backend.agents.factory as factory_mod

    monkeypatch.setattr(settings, "anthropic_api_key", "sk-ant-test")

    mock_cls = MagicMock()
    original = factory_mod._PROVIDER_CONFIG["anthropic"]
    monkeypatch.setitem(factory_mod._PROVIDER_CONFIG, "anthropic", (original[0], mock_cls, original[2]))

    llm = get_llm("claude-sonnet-4-20250514", "anthropic")
    mock_cls.assert_called_once_with(model="claude-sonnet-4-20250514", api_key="sk-ant-test")
    assert llm is mock_cls.return_value


def test_get_llm_google(monkeypatch):
    from backend.config.settings import settings
    import backend.agents.factory as factory_mod

    monkeypatch.setattr(settings, "google_api_key", "goog-test")

    mock_cls = MagicMock()
    original = factory_mod._PROVIDER_CONFIG["google"]
    monkeypatch.setitem(factory_mod._PROVIDER_CONFIG, "google", (original[0], mock_cls, original[2]))

    llm = get_llm("gemini-2.5-flash", "google")
    mock_cls.assert_called_once_with(model="gemini-2.5-flash", api_key="goog-test")
    assert llm is mock_cls.return_value


def test_get_llm_missing_key():
    with pytest.raises(ProviderNotConfiguredError, match="not configured"):
        get_llm("gpt-4o", "openai")


def test_get_llm_unknown_provider():
    with pytest.raises(ProviderNotConfiguredError, match="Unknown provider"):
        get_llm("some-model", "cohere")


def test_get_available_providers_all(monkeypatch):
    from backend.config.settings import settings

    monkeypatch.setattr(settings, "openai_api_key", "k1")
    monkeypatch.setattr(settings, "anthropic_api_key", "k2")
    monkeypatch.setattr(settings, "google_api_key", "k3")
    assert set(get_available_providers()) == {"openai", "anthropic", "google"}


def test_get_available_providers_none():
    assert get_available_providers() == []


def test_get_available_providers_partial(monkeypatch):
    from backend.config.settings import settings

    monkeypatch.setattr(settings, "anthropic_api_key", "k2")
    assert get_available_providers() == ["anthropic"]


def test_get_display_name():
    assert get_display_name("gpt-4o", "openai") == "gpt-4o (openai)"
    assert get_display_name("claude-sonnet-4-20250514", "anthropic") == "claude-sonnet-4-20250514 (anthropic)"


# ---------------------------------------------------------------------------
# Callback tests
# ---------------------------------------------------------------------------


async def test_emitter_on_step():
    bus = MagicMock()
    bus.emit = AsyncMock()
    emitter = AgentEventEmitter("agent-1", bus=bus)

    # Mock browser state
    browser_state = MagicMock()
    browser_state.url = "https://example.com"
    browser_state.title = "Example"
    browser_state.screenshot = "base64data"

    # Mock agent output
    brain = MagicMock()
    brain.thinking = "I need to click the button"
    brain.next_goal = "Click submit"

    agent_output = MagicMock()
    agent_output.current_state = brain
    action_mock = MagicMock()
    action_mock.model_dump.return_value = {"click": {"index": 5}}
    agent_output.action = [action_mock]

    await emitter.on_step(browser_state, agent_output, 3)

    bus.emit.assert_called_once_with(
        "agent:step",
        {
            "agent_id": "agent-1",
            "step": 3,
            "url": "https://example.com",
            "title": "Example",
            "thinking": "I need to click the button",
            "next_goal": "Click submit",
            "actions": [{"click": {"index": 5}}],
            "screenshot": "base64data",
        },
    )


async def test_emitter_on_done():
    bus = MagicMock()
    bus.emit = AsyncMock()
    emitter = AgentEventEmitter("agent-1", bus=bus)

    history = MagicMock()
    history.is_successful.return_value = True
    history.final_result.return_value = "Found the price: $42"
    history.number_of_steps.return_value = 5
    history.total_duration_seconds.return_value = 23.4

    await emitter.on_done(history)

    bus.emit.assert_called_once_with(
        "agent:done",
        {
            "agent_id": "agent-1",
            "success": True,
            "final_result": "Found the price: $42",
            "steps": 5,
            "duration": 23.4,
        },
    )


async def test_emitter_on_error():
    bus = MagicMock()
    bus.emit = AsyncMock()
    emitter = AgentEventEmitter("agent-1", bus=bus)

    await emitter.on_error("Something went wrong")

    bus.emit.assert_called_once_with(
        "agent:error",
        {
            "agent_id": "agent-1",
            "error": "Something went wrong",
        },
    )


async def test_emitter_on_step_swallows_exceptions():
    """Emitter must never break the agent loop."""
    bus = MagicMock()
    bus.emit = AsyncMock(side_effect=RuntimeError("bus broke"))
    emitter = AgentEventEmitter("agent-1", bus=bus)

    browser_state = MagicMock()
    browser_state.url = "https://example.com"
    browser_state.title = "Example"
    browser_state.screenshot = None
    agent_output = MagicMock()
    agent_output.current_state = MagicMock(thinking=None, next_goal="")
    action_mock = MagicMock()
    action_mock.model_dump.return_value = {}
    agent_output.action = [action_mock]

    # Should not raise
    await emitter.on_step(browser_state, agent_output, 1)


# ---------------------------------------------------------------------------
# Wrapper tests
# ---------------------------------------------------------------------------


def test_agent_runner_init():
    config = _make_config()
    runner = AgentRunner(config, "find the price", "https://example.com")
    assert runner.config is config
    assert runner.task_description == "find the price"
    assert runner.start_url == "https://example.com"
    assert runner._stopped is False
    assert runner._agent is None
    assert isinstance(runner.emitter, AgentEventEmitter)


@patch("backend.agents.wrapper.Agent")
@patch("backend.agents.wrapper.get_llm")
async def test_agent_runner_start_success(mock_get_llm, mock_agent_cls):
    mock_get_llm.return_value = MagicMock()

    mock_history = MagicMock()
    mock_history.is_successful.return_value = True
    mock_history.final_result.return_value = "price is $10"
    mock_history.number_of_steps.return_value = 3
    mock_history.total_duration_seconds.return_value = 12.5

    mock_agent = AsyncMock()
    mock_agent.run = AsyncMock(return_value=mock_history)
    mock_agent.close = AsyncMock()
    mock_agent_cls.return_value = mock_agent

    config = _make_config()
    runner = AgentRunner(config, "find the price", "https://shop.example.com")

    result = await runner.start()

    assert result.status == AgentStatus.COMPLETED
    assert result.agent_id == "agent-1"
    assert result.result["success"] is True
    assert result.result["final_result"] == "price is $10"
    assert result.steps_taken == 3
    assert result.time_elapsed > 0
    mock_agent.close.assert_awaited_once()


@patch("backend.agents.wrapper.Agent")
@patch("backend.agents.wrapper.get_llm")
async def test_agent_runner_start_failure(mock_get_llm, mock_agent_cls):
    mock_get_llm.return_value = MagicMock()

    mock_agent = AsyncMock()
    mock_agent.run = AsyncMock(side_effect=RuntimeError("Browser crashed"))
    mock_agent.close = AsyncMock()
    mock_agent_cls.return_value = mock_agent

    config = _make_config()
    runner = AgentRunner(config, "find the price", "https://shop.example.com")

    result = await runner.start()

    assert result.status == AgentStatus.FAILED
    assert result.error == "Browser crashed"
    assert result.time_elapsed > 0
    mock_agent.close.assert_awaited_once()


@patch("backend.agents.wrapper.Agent")
@patch("backend.agents.wrapper.get_llm")
async def test_agent_runner_start_not_successful(mock_get_llm, mock_agent_cls):
    """Agent completes but is_successful() returns False."""
    mock_get_llm.return_value = MagicMock()

    mock_history = MagicMock()
    mock_history.is_successful.return_value = False
    mock_history.final_result.return_value = None
    mock_history.number_of_steps.return_value = 10
    mock_history.total_duration_seconds.return_value = 60.0

    mock_agent = AsyncMock()
    mock_agent.run = AsyncMock(return_value=mock_history)
    mock_agent.close = AsyncMock()
    mock_agent_cls.return_value = mock_agent

    config = _make_config()
    runner = AgentRunner(config, "find the price", "https://shop.example.com")

    result = await runner.start()

    assert result.status == AgentStatus.FAILED


async def test_agent_runner_stop():
    config = _make_config()
    runner = AgentRunner(config, "find the price", "https://example.com")
    runner._agent = MagicMock()
    runner._agent.stop = MagicMock()

    await runner.stop()

    assert runner._stopped is True
    runner._agent.stop.assert_called_once()


async def test_agent_runner_cleanup():
    config = _make_config()
    runner = AgentRunner(config, "find the price", "https://example.com")
    mock_agent = AsyncMock()
    mock_agent.close = AsyncMock()
    runner._agent = mock_agent

    await runner.cleanup()

    mock_agent.close.assert_awaited_once()
    assert runner._agent is None


async def test_agent_runner_cleanup_handles_error():
    """Cleanup should not raise even if close() fails."""
    config = _make_config()
    runner = AgentRunner(config, "find the price", "https://example.com")
    mock_agent = AsyncMock()
    mock_agent.close = AsyncMock(side_effect=RuntimeError("close failed"))
    runner._agent = mock_agent

    await runner.cleanup()
    assert runner._agent is None
