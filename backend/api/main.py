from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from backend.config.settings import settings
from backend.scoring.store import scoring_store
from backend.tasks.registry import TaskRegistry
from backend.runner.duel import DuelManager
from backend.api.ws.manager import ConnectionManager
from backend.api.ws.stream import DuelStreamBridge
from backend.api.routes.duels import router as duels_router
from backend.api.routes.tasks import router as tasks_router
from backend.api.routes.leaderboard import router as leaderboard_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await scoring_store.init_db()
    await TaskRegistry().load()
    app.state.ws_manager = ConnectionManager()
    app.state.stream_bridge = DuelStreamBridge(app.state.ws_manager)
    app.state.duel_manager = DuelManager()
    logger.info("AgentDuel API started")
    yield
    # Shutdown
    await scoring_store.close()
    logger.info("AgentDuel API shut down")


app = FastAPI(title="AgentDuel API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(duels_router)
app.include_router(tasks_router)
app.include_router(leaderboard_router)


@app.get("/api/health")
async def health():
    return {"status": "ok"}


@app.websocket("/ws/duel/{duel_id}")
async def websocket_duel(websocket: WebSocket, duel_id: str):
    manager: ConnectionManager = app.state.ws_manager
    await manager.connect(duel_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(duel_id, websocket)
