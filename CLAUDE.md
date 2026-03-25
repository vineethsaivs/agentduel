# AgentDuel

## Project Overview
Platform where AI agents compete head-to-head on real browser tasks. Uses browser-use for browser automation, LangGraph for duel orchestration, ELO ratings for ranking, and a React dashboard for live viewing.

## Tech Stack
- **Backend**: Python 3.11+, FastAPI, browser-use, LangGraph 1.x, OpenAI/Anthropic/Google LLMs, SQLite
- **Frontend**: React 18, Vite, TypeScript, Tailwind CSS, Recharts, lucide-react
- **Protocols**: WebSocket for live streaming, MCP for tool exposure

## Architecture
- `backend/core/` — Shared types, exceptions, event bus (CAREFUL — everything imports from here)
- `backend/config/` — Pydantic settings from .env
- `backend/tasks/` — Task loader, registry, validator (reads YAML from tasks/)
- `backend/agents/` — browser-use agent wrapper + factory for multi-LLM support
- `backend/runner/` — LangGraph duel orchestrator: runs 2 agents in parallel, judges winner
- `backend/scoring/` — ELO rating engine + SQLite persistence
- `backend/api/` — FastAPI + WebSocket server
- `backend/mcp_server/` — MCP server exposing duel as a tool
- `frontend/` — React dashboard with side-by-side browser views
- `tasks/` — YAML task definition files
- `cli/` — CLI entry point

## Key Commands
```bash
# Install
pip install -e ".[dev]"
playwright install chromium

# Run backend
uvicorn backend.api.main:app --reload --port 8000

# Run frontend
cd frontend && npm install && npm run dev

# Run CLI duel
python -m cli.main duel --task "find cheapest flight" --agent1 gpt-4o --agent2 gpt-4o-mini

# Run tests
pytest tests/ -v

# Type check
mypy backend/ --ignore-missing-imports
```

## Coding Rules
- Python 3.11+ with full type hints
- async/await for ALL I/O operations
- Pydantic v2 models for all data structures in core/types.py
- loguru for logging, NEVER print()
- browser-use Agent for all browser automation — never raw Playwright
- LangGraph StateGraph for duel orchestration
- All LLM prompts live in backend/agents/ — never inline
- Tasks are YAML files in tasks/ — loaded by backend/tasks/loader.py
- WebSocket messages: {"type": "...", "data": {...}}
- Frontend: functional React with hooks, Tailwind only
- Keep imports relative within backend package

## File Ownership (for parallel Claude Code sessions)
- Session 1 OWNS: backend/core/, backend/config/, backend/tasks/, tasks/
- Session 2 OWNS: backend/agents/
- Session 3 OWNS: backend/runner/, backend/scoring/
- Session 4 OWNS: backend/api/
- Session 5 OWNS: frontend/
- Session 6 OWNS: backend/mcp_server/, cli/, tests/

## Environment Variables
- OPENAI_API_KEY — Required for GPT-4o agents
- ANTHROPIC_API_KEY — Optional, for Claude agents
- GOOGLE_API_KEY — Optional, for Gemini agents
- DATABASE_URL — SQLite path (default: data/agentduel.db)
- BROWSER_HEADLESS — true/false (default: false)
- DUEL_TIME_LIMIT — Max seconds per duel (default: 300)
