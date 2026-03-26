from __future__ import annotations

from loguru import logger

from browser_use.agent.views import AgentOutput, AgentHistoryList
from browser_use.browser.views import BrowserStateSummary

from backend.core.events import EventBus, event_bus


class AgentEventEmitter:
    """Bridges browser-use agent callbacks to the EventBus."""

    def __init__(self, agent_id: str, bus: EventBus | None = None) -> None:
        self.agent_id = agent_id
        self._bus = bus or event_bus

    async def on_step(
        self,
        browser_state: BrowserStateSummary,
        agent_output: AgentOutput,
        step_num: int,
    ) -> None:
        """Emit agent:step event. Used as register_new_step_callback."""
        try:
            brain = agent_output.current_state
            actions = [a.model_dump(exclude_none=True) for a in agent_output.action]

            await self._bus.emit(
                "agent:step",
                {
                    "agent_id": self.agent_id,
                    "step": step_num,
                    "url": browser_state.url,
                    "title": browser_state.title,
                    "thinking": brain.thinking,
                    "next_goal": brain.next_goal,
                    "actions": actions,
                    "screenshot": browser_state.screenshot,
                },
            )
        except Exception as e:
            logger.error(f"Error emitting agent:step for {self.agent_id}: {e}")

    async def on_done(self, history: AgentHistoryList) -> None:
        """Emit agent:done event. Used as register_done_callback."""
        try:
            await self._bus.emit(
                "agent:done",
                {
                    "agent_id": self.agent_id,
                    "success": history.is_successful(),
                    "final_result": history.final_result(),
                    "steps": history.number_of_steps(),
                    "duration": history.total_duration_seconds(),
                },
            )
        except Exception as e:
            logger.error(f"Error emitting agent:done for {self.agent_id}: {e}")

    async def on_error(self, error: str) -> None:
        """Emit agent:error event."""
        try:
            await self._bus.emit(
                "agent:error",
                {
                    "agent_id": self.agent_id,
                    "error": error,
                },
            )
        except Exception as e:
            logger.error(f"Error emitting agent:error for {self.agent_id}: {e}")
