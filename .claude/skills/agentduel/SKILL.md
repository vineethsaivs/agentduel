---
name: agentduel
description: AgentDuel project conventions and patterns
---

# AgentDuel Skill

## Duel Architecture (LangGraph)
The duel orchestrator is a LangGraph StateGraph:
1. **init** — Load task YAML, create 2 browser-use agents with different LLMs
2. **run_parallel** — Launch both agents on the same task concurrently
3. **monitor** — Stream screenshots/actions via EventBus, check completion
4. **judge** — Compare results: who finished first? who got it right?
5. **score** — Update ELO ratings based on outcome

## browser-use Agent Pattern
```python
from browser_use import Agent, Browser
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(model="gpt-4o")
browser = Browser(headless=False)
agent = Agent(task="Find cheapest flight SFO to Tokyo", llm=llm, browser=browser)
result = await agent.run()
```

## Task YAML Format
```yaml
id: find-cheapest-flight
name: "Find Cheapest Flight"
description: "Find the cheapest round-trip flight from SFO to Tokyo in April"
start_url: "https://www.google.com/travel/flights"
time_limit: 120
success_criteria:
  type: extraction
  fields: ["price", "airline", "departure_time"]
difficulty: medium
tags: ["travel", "search", "comparison"]
```

## WebSocket Message Protocol
```json
{"type": "screenshot", "data": {"agent_id": "agent_1", "image_b64": "...", "step": 5}}
{"type": "action", "data": {"agent_id": "agent_1", "action": "click", "element": "Search"}}
{"type": "thinking", "data": {"agent_id": "agent_1", "thought": "I see the search results..."}}
{"type": "status", "data": {"agent_id": "agent_1", "status": "running", "progress": 0.6}}
{"type": "duel_result", "data": {"winner": "agent_1", "reason": "completed_first"}}
```

## File Ownership (for parallel sessions)
- Session 1 OWNS: backend/core/, backend/config/, backend/tasks/, tasks/
- Session 2 OWNS: backend/agents/
- Session 3 OWNS: backend/runner/, backend/scoring/
- Session 4 OWNS: backend/api/
- Session 5 OWNS: frontend/
- Session 6 OWNS: backend/mcp_server/, cli/, tests/
