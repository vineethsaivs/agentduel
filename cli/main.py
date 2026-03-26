"""AgentDuel CLI — run duels, list tasks, view leaderboard, start server."""
from __future__ import annotations

import argparse
import asyncio
import sys

from loguru import logger


def _build_parser() -> argparse.ArgumentParser:
    """Build and return the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="agentduel",
        description="AI agents compete head-to-head on real browser tasks",
    )
    sub = parser.add_subparsers(dest="command")

    # --- duel ---
    duel_p = sub.add_parser("duel", help="Run a head-to-head duel")
    duel_p.add_argument("--task", required=True, help="Task ID to run")
    duel_p.add_argument("--agent1", default="gpt-4o", help="Model name for agent 1")
    duel_p.add_argument("--agent2", default="gpt-4o-mini", help="Model name for agent 2")
    duel_p.add_argument("--provider1", default="openai", help="Provider for agent 1")
    duel_p.add_argument("--provider2", default="openai", help="Provider for agent 2")
    duel_p.add_argument("--headless", action="store_true", help="Run browser in headless mode")
    duel_p.add_argument("--timeout", type=int, default=300, help="Duel timeout in seconds")

    # --- tasks ---
    sub.add_parser("tasks", help="List available tasks")

    # --- leaderboard ---
    sub.add_parser("leaderboard", help="Show ELO leaderboard")

    # --- server ---
    srv_p = sub.add_parser("server", help="Start the API server")
    srv_p.add_argument("--port", type=int, default=8000, help="Port to listen on")
    srv_p.add_argument("--reload", action="store_true", help="Enable auto-reload")

    return parser


async def _run_duel(args: argparse.Namespace) -> None:
    """Execute a duel between two agents."""
    from backend.core.events import event_bus
    from backend.core.types import AgentConfig, DuelRequest, DuelStatus
    from backend.runner.duel import DuelManager
    from backend.scoring.store import scoring_store
    from backend.tasks.registry import TaskRegistry

    await scoring_store.init_db()
    await TaskRegistry().load()

    # Subscribe to events for terminal output
    async def on_step(data: dict) -> None:
        agent_id = data.get("agent_id", "?")
        step = data.get("step", "?")
        url = data.get("url", "")
        thinking = data.get("thinking", "")
        logger.info(f"[{agent_id}] Step {step}: {url} — {thinking}")

    async def on_done(data: dict) -> None:
        agent_id = data.get("agent_id", "?")
        success = data.get("success", False)
        duration = data.get("duration", 0)
        logger.info(f"[{agent_id}] Done: success={success}, duration={duration:.1f}s")

    async def on_duel_completed(data: dict) -> None:
        logger.info(f"Duel completed: {data}")

    async def on_elo_updated(data: dict) -> None:
        r1 = data.get("rating1", {})
        r2 = data.get("rating2", {})
        logger.info(
            f"ELO updated: {r1.get('model_name', '?')}={r1.get('rating', '?'):.1f}, "
            f"{r2.get('model_name', '?')}={r2.get('rating', '?'):.1f}"
        )

    event_bus.on("agent:step", on_step)
    event_bus.on("agent:done", on_done)
    event_bus.on("duel_completed", on_duel_completed)
    event_bus.on("elo_updated", on_elo_updated)

    try:
        manager = DuelManager()
        request = DuelRequest(
            task_id=args.task,
            agent1=AgentConfig(
                agent_id="agent1",
                model_name=args.agent1,
                provider=args.provider1,
                display_name=f"{args.agent1} ({args.provider1})",
            ),
            agent2=AgentConfig(
                agent_id="agent2",
                model_name=args.agent2,
                provider=args.provider2,
                display_name=f"{args.agent2} ({args.provider2})",
            ),
        )

        logger.info(f"Starting duel: {args.agent1} vs {args.agent2} on task '{args.task}'")
        duel_id = await manager.start_duel(request)
        logger.info(f"Duel ID: {duel_id}")

        # Poll until done
        while True:
            status = await manager.get_status(duel_id)
            if status["status"] in (
                DuelStatus.COMPLETED.value,
                DuelStatus.ERROR.value,
                DuelStatus.TIMEOUT.value,
            ):
                break
            await asyncio.sleep(1.0)

        # Print result summary
        result = await manager.get_result(duel_id)
        if result is not None:
            logger.info("=" * 60)
            logger.info("DUEL RESULT")
            logger.info(f"  Outcome: {result.outcome.value}")
            logger.info(f"  Reason:  {result.reason}")
            logger.info(
                f"  Agent 1 ({args.agent1}): "
                f"status={result.agent1_result.status.value}, "
                f"time={result.agent1_result.time_elapsed:.1f}s, "
                f"steps={result.agent1_result.steps_taken}"
            )
            logger.info(
                f"  Agent 2 ({args.agent2}): "
                f"status={result.agent2_result.status.value}, "
                f"time={result.agent2_result.time_elapsed:.1f}s, "
                f"steps={result.agent2_result.steps_taken}"
            )
            logger.info("=" * 60)
        else:
            logger.warning(f"Duel {duel_id} ended with status: {status['status']}")
    finally:
        event_bus.off("agent:step", on_step)
        event_bus.off("agent:done", on_done)
        event_bus.off("duel_completed", on_duel_completed)
        event_bus.off("elo_updated", on_elo_updated)


async def _list_tasks(args: argparse.Namespace) -> None:
    """List all available tasks."""
    from backend.tasks.registry import TaskRegistry

    await TaskRegistry().load()
    tasks = TaskRegistry().list_all()

    logger.info(f"{'ID':<30} {'Name':<30} {'Difficulty':<12} {'Time':<8} {'Tags'}")
    logger.info("-" * 100)
    for t in tasks:
        tags = ", ".join(t.tags)
        logger.info(f"{t.id:<30} {t.name:<30} {t.difficulty.value:<12} {t.time_limit:<8} {tags}")


async def _show_leaderboard(args: argparse.Namespace) -> None:
    """Show ELO leaderboard."""
    from backend.scoring.leaderboard import get_leaderboard
    from backend.scoring.store import scoring_store

    await scoring_store.init_db()
    ratings = await get_leaderboard()

    if not ratings:
        logger.info("Leaderboard is empty — no duels have been scored yet.")
        return

    logger.info(
        f"{'Rank':<6} {'Model':<25} {'Provider':<12} {'Rating':<10} "
        f"{'W':<5} {'L':<5} {'D':<5} {'Total'}"
    )
    logger.info("-" * 80)
    for i, r in enumerate(ratings, 1):
        logger.info(
            f"{i:<6} {r.model_name:<25} {r.provider:<12} {r.rating:<10.1f} "
            f"{r.wins:<5} {r.losses:<5} {r.draws:<5} {r.total_duels}"
        )


def _run_server(args: argparse.Namespace) -> None:
    """Start the FastAPI server."""
    import uvicorn

    logger.info(f"Starting AgentDuel server on port {args.port}")
    uvicorn.run(
        "backend.api.main:app",
        host="0.0.0.0",
        port=args.port,
        reload=args.reload,
    )


def main() -> None:
    """CLI entry point."""
    from dotenv import load_dotenv

    load_dotenv()

    logger.remove()
    logger.add(sys.stderr, level="INFO")

    parser = _build_parser()
    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        return

    if args.command == "duel":
        asyncio.run(_run_duel(args))
    elif args.command == "tasks":
        asyncio.run(_list_tasks(args))
    elif args.command == "leaderboard":
        asyncio.run(_show_leaderboard(args))
    elif args.command == "server":
        _run_server(args)


if __name__ == "__main__":
    main()
