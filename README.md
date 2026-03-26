# AgentDuel

**AI vs AI -- Watch LLM-powered agents compete on real browser tasks, side by side.**

Built with [browser-use](https://github.com/browser-use/browser-use) | LangGraph | FastAPI | React | ELO Rating System

---

## What It Does

Pick a task. Pick two AI agents (GPT-4o vs GPT-4o-mini, GPT-4o vs Claude, etc.). Watch them race to complete the task in live browsers. The winner earns ELO points.

1. **Define** a task (find a price, compare products, fill a form, look up facts)
2. **Pick** two AI agents powered by different LLMs
3. **Watch** them work side-by-side in real browser sessions
4. **Judge** results automatically -- speed, accuracy, completion
5. **Track** ELO ratings on the leaderboard over time

### Example Duel

```
$ agentduel duel --task find-github-stars --agent1 gpt-4o --agent2 gpt-4o-mini

Starting duel: gpt-4o vs gpt-4o-mini on task 'find-github-stars'
[agent2] Step 5: navigated to browser-use repo -- found 84.4k stars
[agent2] Done: success=True, duration=72.6s

DUEL RESULT
  Outcome: agent_2_win
  Reason:  Agent 2 completed the task; Agent 1 did not
  Agent 1 (gpt-4o):      status=timeout, time=183.6s
  Agent 2 (gpt-4o-mini): status=completed, time=95.4s, steps=7
  ELO updated: gpt-4o=1184, gpt-4o-mini=1216
```

---

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+ (for the frontend dashboard)
- At least one LLM API key (OpenAI, Anthropic, or Google)

### Installation

```bash
git clone https://github.com/vineethsaivs/agentduel.git
cd agentduel

# Install Python dependencies
pip install -e ".[dev]"

# Install browser for automation
playwright install chromium

# Configure API keys
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY (required), plus optional ANTHROPIC_API_KEY and GOOGLE_API_KEY
```

### Run a Duel (CLI)

```bash
# GPT-4o vs GPT-4o-mini on finding GitHub stars
agentduel duel --task find-github-stars --agent1 gpt-4o --agent2 gpt-4o-mini

# Cross-provider: GPT-4o vs Claude
agentduel duel --task find-product-price --agent1 gpt-4o --agent2 claude-sonnet-4-20250514 --provider2 anthropic

# Run headless (no visible browser windows)
agentduel duel --task find-wikipedia-fact --agent1 gpt-4o --agent2 gpt-4o-mini --headless

# Custom timeout
agentduel duel --task compare-weather --agent1 gpt-4o --agent2 gpt-4o-mini --timeout 600
```

### Run the Full Stack (API + Dashboard)

```bash
# Terminal 1: Backend
uvicorn backend.api.main:app --reload --port 8000

# Terminal 2: Frontend
cd frontend && npm install && npm run dev
```

Open http://localhost:5173 to see the dashboard with side-by-side browser views, live action logs, and the ELO leaderboard.

### Other CLI Commands

```bash
# List available tasks
agentduel tasks

# View ELO leaderboard
agentduel leaderboard

# Start the API server
agentduel server --port 8000
```

---

## Architecture

```
agentduel/
├── backend/
│   ├── core/          # Shared types, exceptions, event bus
│   ├── config/        # Pydantic settings from .env
│   ├── tasks/         # Task loader, registry, validator
│   ├── agents/        # browser-use agent wrapper + LLM factory
│   ├── runner/        # LangGraph duel orchestrator (parallel agents + judge)
│   ├── scoring/       # ELO rating engine + SQLite persistence
│   ├── api/           # FastAPI REST + WebSocket server
│   └── mcp_server/    # MCP server exposing duels as tools
├── frontend/          # React 18 + Vite + TypeScript + Tailwind dashboard
├── tasks/             # YAML task definitions
├── cli/               # CLI entry point
└── tests/             # 106 tests covering all modules
```

### How a Duel Works

```
CLI/API Request
    │
    ▼
┌─────────────────────────────────────┐
│  LangGraph StateGraph (runner/)     │
│                                     │
│  ┌──────────┐    ┌──────────┐      │
│  │  Agent 1  │    │  Agent 2  │     │   Parallel execution
│  │ (browser- │    │ (browser- │     │   Each agent gets its own
│  │  use +    │    │  use +    │     │   browser instance
│  │  LLM)     │    │  LLM)     │     │
│  └─────┬─────┘    └─────┬────┘     │
│        │                │           │
│        ▼                ▼           │
│  ┌──────────────────────────┐      │
│  │         Judge            │      │   Determines winner based on
│  │  (completion, speed,     │      │   success, time, steps
│  │   accuracy)              │      │
│  └─────────┬────────────────┘      │
│            │                        │
│            ▼                        │
│  ┌──────────────────────────┐      │
│  │      ELO Update          │      │   Updates ratings in SQLite
│  │    (K=32, scoring/)      │      │
│  └──────────────────────────┘      │
└─────────────────────────────────────┘
    │
    ▼
WebSocket → React Dashboard (live updates)
```

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Browser Automation | [browser-use](https://github.com/browser-use/browser-use) 0.12.x |
| Agent Orchestration | LangGraph 1.x (StateGraph with parallel nodes) |
| LLM Providers | OpenAI (GPT-4o, GPT-4.1, etc.), Anthropic (Claude), Google (Gemini) |
| Backend Framework | FastAPI with async/await throughout |
| Live Streaming | WebSocket with JSON messages |
| Rating System | ELO (K-factor=32) with SQLite persistence |
| Frontend | React 18, Vite, TypeScript, Tailwind CSS |
| Charts | Recharts |
| Icons | lucide-react |
| Tool Protocol | MCP (Model Context Protocol) server |

---

## Task Definitions

Tasks are YAML files in `tasks/`. Each defines what the agents need to accomplish:

```yaml
# tasks/find-github-stars.yaml
id: find-github-stars
name: "Find GitHub Stars"
description: "Find the number of GitHub stars for the browser-use repository"
start_url: "https://github.com"
time_limit: 180
success_criteria:
  type: extraction
  fields: ["star_count", "repo_url"]
difficulty: easy
tags: ["github", "search", "extraction"]
```

### Built-in Tasks

| Task | Description | Difficulty |
|------|-------------|-----------|
| `find-github-stars` | Find star count for a GitHub repo | Easy |
| `find-product-price` | Find MacBook Air M4 price on Apple.com | Easy |
| `find-wikipedia-fact` | Look up Tokyo's population on Wikipedia | Easy |
| `fill-contact-form` | Fill out a web form with multiple field types | Medium |
| `compare-weather` | Compare weather in Tokyo vs New York | Medium |
| `search-and-summarize` | Search and summarize top 3 AI news headlines | Hard |

Create your own by adding YAML files to the `tasks/` directory.

---

## Supported Models

| Provider | Models | Env Variable |
|----------|--------|-------------|
| OpenAI | gpt-4o, gpt-4o-mini, gpt-4.1, gpt-4.1-mini, gpt-4.1-nano, o3-mini | `OPENAI_API_KEY` |
| Anthropic | claude-sonnet-4-20250514, claude-haiku-4-5 | `ANTHROPIC_API_KEY` |
| Google | gemini-2.5-flash, gemini-2.5-pro | `GOOGLE_API_KEY` |

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check |
| `GET` | `/api/tasks` | List all tasks |
| `GET` | `/api/tasks/{id}` | Get task details |
| `POST` | `/api/duels` | Start a new duel |
| `GET` | `/api/duels/{id}` | Get duel status/result |
| `GET` | `/api/duels` | Duel history |
| `GET` | `/api/leaderboard` | ELO leaderboard |
| `WS` | `/ws/duel/{id}` | Live duel stream |

---

## Development

```bash
# Run tests (106 tests)
pytest tests/ -v

# Type checking
mypy backend/ --ignore-missing-imports

# Linting
ruff check backend/ cli/ tests/
ruff format backend/ cli/ tests/
```

---

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `OPENAI_API_KEY` | Yes* | -- | OpenAI API key |
| `ANTHROPIC_API_KEY` | No | -- | Anthropic API key (for Claude agents) |
| `GOOGLE_API_KEY` | No | -- | Google API key (for Gemini agents) |
| `BROWSER_HEADLESS` | No | `false` | Run browsers without visible windows |
| `DUEL_TIME_LIMIT` | No | `300` | Max seconds per duel |
| `DATABASE_URL` | No | `sqlite+aiosqlite:///data/agentduel.db` | SQLite database path |
| `LOG_LEVEL` | No | `INFO` | Logging level |
| `API_PORT` | No | `8000` | Backend API port |

\* At least one LLM provider API key is required.

---

## License

MIT
