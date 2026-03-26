from __future__ import annotations

import asyncio
import time

from loguru import logger

from browser_use import Agent, BrowserProfile

from backend.core.types import AgentConfig, AgentResult, AgentStatus
from backend.config.settings import settings
from .factory import get_llm
from .callbacks import AgentEventEmitter


class AgentRunner:
    """Creates and runs a browser-use Agent for a single duel participant."""

    def __init__(self, config: AgentConfig, task_description: str, start_url: str) -> None:
        self.config = config
        self.task_description = task_description
        self.start_url = start_url
        self.emitter = AgentEventEmitter(config.agent_id)
        self._stopped = False
        self._agent: Agent | None = None

    async def start(self) -> AgentResult:
        """Run the browser-use agent and return the result."""
        start_time = time.monotonic()
        try:
            llm = get_llm(self.config.model_name, self.config.provider)
            task = f"Go to {self.start_url} and {self.task_description}"
            profile = BrowserProfile(headless=settings.browser_headless)

            self._agent = Agent(
                task=task,
                llm=llm,  # type: ignore[arg-type]
                browser_profile=profile,
                register_new_step_callback=self.emitter.on_step,
                register_done_callback=self.emitter.on_done,
                register_should_stop_callback=self._should_stop,
            )

            history = await self._agent.run(max_steps=100)

            elapsed = time.monotonic() - start_time
            is_success = history.is_successful()

            if is_success is True:
                status = AgentStatus.COMPLETED
            elif self._stopped:
                status = AgentStatus.TIMEOUT
            else:
                status = AgentStatus.FAILED

            return AgentResult(
                agent_id=self.config.agent_id,
                status=status,
                result={
                    "final_result": history.final_result(),
                    "success": is_success,
                },
                steps_taken=history.number_of_steps(),
                time_elapsed=elapsed,
            )

        except asyncio.CancelledError:
            elapsed = time.monotonic() - start_time
            logger.warning(f"Agent {self.config.agent_id} was cancelled")
            return AgentResult(
                agent_id=self.config.agent_id,
                status=AgentStatus.TIMEOUT,
                time_elapsed=elapsed,
                error="Agent was cancelled",
            )

        except Exception as e:
            elapsed = time.monotonic() - start_time
            error_msg = str(e)
            logger.error(f"Agent {self.config.agent_id} failed: {error_msg}")
            await self.emitter.on_error(error_msg)
            return AgentResult(
                agent_id=self.config.agent_id,
                status=AgentStatus.FAILED,
                time_elapsed=elapsed,
                error=error_msg,
            )

        finally:
            await self.cleanup()

    async def _should_stop(self) -> bool:
        """Check if agent has been asked to stop."""
        return self._stopped

    async def stop(self) -> None:
        """Signal the agent to stop."""
        self._stopped = True
        if self._agent is not None:
            self._agent.stop()

    async def cleanup(self) -> None:
        """Close the agent's browser and release resources."""
        try:
            if self._agent is not None:
                await self._agent.close()
        except Exception as e:
            logger.error(f"Error cleaning up agent {self.config.agent_id}: {e}")
        finally:
            self._agent = None
