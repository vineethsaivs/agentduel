# API Server

FastAPI + WebSocket server.

## Route Structure
- POST /api/duels/start — Start a new duel
- GET /api/duels/{duel_id} — Get duel status/result
- GET /api/duels/history — List past duels
- GET /api/tasks — List available tasks
- GET /api/tasks/{task_id} — Get task details
- GET /api/leaderboard — Get ELO leaderboard
- GET /api/leaderboard/{model} — Get model stats
- WS /ws/duel/{duel_id} — Live duel stream

## WebSocket Protocol
All messages are JSON: {"type": "...", "data": {...}}
Types: screenshot, action, thinking, status, duel_result, error

## CORS: Allow frontend_url from settings
## Background tasks: asyncio.create_task() for duel execution
