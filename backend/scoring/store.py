from __future__ import annotations

import aiosqlite
from loguru import logger

from backend.config.settings import settings
from backend.core.types import DuelResult, EloRating


class ScoringStore:
    """SQLite persistence for ELO ratings and duel history."""

    def __init__(self, db_path: str | None = None) -> None:
        if db_path is None:
            db_path = settings.database_url.split("///", 1)[-1]
        self._db_path = db_path
        # For :memory: databases, hold a persistent connection
        self._persistent_conn: aiosqlite.Connection | None = None

    async def _get_conn(self) -> aiosqlite.Connection:
        if self._db_path == ":memory:":
            if self._persistent_conn is None:
                self._persistent_conn = await aiosqlite.connect(":memory:")
                self._persistent_conn.row_factory = aiosqlite.Row
            return self._persistent_conn
        conn = await aiosqlite.connect(self._db_path)
        conn.row_factory = aiosqlite.Row
        return conn

    async def _release_conn(self, conn: aiosqlite.Connection) -> None:
        if self._db_path != ":memory:":
            await conn.close()

    async def init_db(self) -> None:
        conn = await self._get_conn()
        try:
            await conn.execute(
                """
                CREATE TABLE IF NOT EXISTS ratings (
                    model_name TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    rating REAL NOT NULL DEFAULT 1200.0,
                    wins INTEGER NOT NULL DEFAULT 0,
                    losses INTEGER NOT NULL DEFAULT 0,
                    draws INTEGER NOT NULL DEFAULT 0,
                    total_duels INTEGER NOT NULL DEFAULT 0,
                    PRIMARY KEY (model_name, provider)
                )
                """
            )
            await conn.execute(
                """
                CREATE TABLE IF NOT EXISTS duel_history (
                    duel_id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL,
                    agent1_model TEXT NOT NULL,
                    agent1_provider TEXT NOT NULL,
                    agent2_model TEXT NOT NULL,
                    agent2_provider TEXT NOT NULL,
                    outcome TEXT NOT NULL,
                    reason TEXT NOT NULL DEFAULT '',
                    agent1_time REAL NOT NULL DEFAULT 0.0,
                    agent2_time REAL NOT NULL DEFAULT 0.0,
                    timestamp TEXT NOT NULL
                )
                """
            )
            await conn.commit()
            logger.info("Scoring database initialized")
        finally:
            await self._release_conn(conn)

    async def get_rating(self, model_name: str, provider: str) -> EloRating:
        conn = await self._get_conn()
        try:
            cursor = await conn.execute(
                "SELECT * FROM ratings WHERE model_name = ? AND provider = ?",
                (model_name, provider),
            )
            row = await cursor.fetchone()
            if row is None:
                return EloRating(model_name=model_name, provider=provider)
            return EloRating(
                model_name=row["model_name"],
                provider=row["provider"],
                rating=row["rating"],
                wins=row["wins"],
                losses=row["losses"],
                draws=row["draws"],
                total_duels=row["total_duels"],
            )
        finally:
            await self._release_conn(conn)

    async def save_rating(self, rating: EloRating) -> None:
        conn = await self._get_conn()
        try:
            await conn.execute(
                """
                INSERT OR REPLACE INTO ratings
                    (model_name, provider, rating, wins, losses, draws, total_duels)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    rating.model_name,
                    rating.provider,
                    rating.rating,
                    rating.wins,
                    rating.losses,
                    rating.draws,
                    rating.total_duels,
                ),
            )
            await conn.commit()
        finally:
            await self._release_conn(conn)

    async def save_duel(self, result: DuelResult) -> None:
        conn = await self._get_conn()
        try:
            await conn.execute(
                """
                INSERT INTO duel_history
                    (duel_id, task_id, agent1_model, agent1_provider,
                     agent2_model, agent2_provider, outcome, reason,
                     agent1_time, agent2_time, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    result.duel_id,
                    result.task_id,
                    result.agent1_result.agent_id,
                    "",
                    result.agent2_result.agent_id,
                    "",
                    result.outcome.value,
                    result.reason,
                    result.agent1_result.time_elapsed,
                    result.agent2_result.time_elapsed,
                    result.started_at.isoformat(),
                ),
            )
            await conn.commit()
        finally:
            await self._release_conn(conn)

    async def get_history(self, limit: int = 50) -> list[dict]:
        conn = await self._get_conn()
        try:
            cursor = await conn.execute(
                "SELECT * FROM duel_history ORDER BY timestamp DESC LIMIT ?",
                (limit,),
            )
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
        finally:
            await self._release_conn(conn)

    async def get_all_ratings(self) -> list[EloRating]:
        conn = await self._get_conn()
        try:
            cursor = await conn.execute(
                "SELECT * FROM ratings ORDER BY rating DESC"
            )
            rows = await cursor.fetchall()
            return [
                EloRating(
                    model_name=row["model_name"],
                    provider=row["provider"],
                    rating=row["rating"],
                    wins=row["wins"],
                    losses=row["losses"],
                    draws=row["draws"],
                    total_duels=row["total_duels"],
                )
                for row in rows
            ]
        finally:
            await self._release_conn(conn)

    async def get_model_history(
        self, model_name: str, provider: str, limit: int = 20
    ) -> list[dict]:
        conn = await self._get_conn()
        try:
            cursor = await conn.execute(
                """
                SELECT * FROM duel_history
                WHERE agent1_model = ? OR agent2_model = ?
                ORDER BY timestamp DESC LIMIT ?
                """,
                (model_name, model_name, limit),
            )
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
        finally:
            await self._release_conn(conn)

    async def close(self) -> None:
        if self._persistent_conn is not None:
            await self._persistent_conn.close()
            self._persistent_conn = None


scoring_store = ScoringStore()
