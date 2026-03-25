# Duel Runner

LangGraph duel orchestrator.

## Architecture
- graph.py — LangGraph StateGraph: init → run_parallel → monitor → judge → score
- duel.py — DuelManager class that manages active duels
- judge.py — Judges duel outcomes (who finished first, who got correct results)

## LangGraph Pattern
```python
from langgraph.graph import StateGraph, END

graph = StateGraph(DuelState)
graph.add_node("init", init_duel)
graph.add_node("run", run_agents)
graph.add_node("judge", judge_results)
graph.add_node("score", update_scores)
graph.set_entry_point("init")
graph.add_edge("init", "run")
graph.add_edge("run", "judge")
graph.add_edge("judge", "score")
graph.add_edge("score", END)
```

## IMPORTANT: Both agents run concurrently via asyncio.gather() inside the "run" node.
## IMPORTANT: Emit events at every stage for WebSocket streaming.
