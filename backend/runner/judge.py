from __future__ import annotations

from backend.core.types import AgentResult, AgentStatus, DuelOutcome, TaskDefinition


def judge_duel(
    agent1_result: AgentResult,
    agent2_result: AgentResult,
    task: TaskDefinition,
) -> tuple[DuelOutcome, str]:
    """Judge the outcome of a duel based on agent results.

    Returns (outcome, reason).
    """
    a1_ok = agent1_result.status == AgentStatus.COMPLETED
    a2_ok = agent2_result.status == AgentStatus.COMPLETED

    # Both failed or timed out
    if not a1_ok and not a2_ok:
        return DuelOutcome.BOTH_FAILED, "Both agents failed to complete the task"

    # One completed, the other didn't
    if a1_ok and not a2_ok:
        return DuelOutcome.AGENT_1_WIN, "Agent 1 completed the task; Agent 2 did not"
    if a2_ok and not a1_ok:
        return DuelOutcome.AGENT_2_WIN, "Agent 2 completed the task; Agent 1 did not"

    # Both completed — compare times
    t1 = agent1_result.time_elapsed
    t2 = agent2_result.time_elapsed
    time_diff = abs(t1 - t2)

    if time_diff > 5.0:
        if t1 < t2:
            return (
                DuelOutcome.AGENT_1_WIN,
                f"Agent 1 was faster ({t1:.1f}s vs {t2:.1f}s)",
            )
        return (
            DuelOutcome.AGENT_2_WIN,
            f"Agent 2 was faster ({t2:.1f}s vs {t1:.1f}s)",
        )

    # Close times — compare result data volume
    data1 = len(str(agent1_result.result))
    data2 = len(str(agent2_result.result))

    if data1 != data2:
        if data1 > data2:
            return DuelOutcome.AGENT_1_WIN, "Agent 1 produced more result data"
        return DuelOutcome.AGENT_2_WIN, "Agent 2 produced more result data"

    return DuelOutcome.DRAW, "Both agents completed with similar performance"
