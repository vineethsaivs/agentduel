---
name: langgraph-duel
description: LangGraph patterns for the duel orchestrator
---

# LangGraph Duel Patterns

## State Definition
```python
from typing import TypedDict

class DuelState(TypedDict):
    duel_id: str
    task: dict
    agent1_config: dict
    agent2_config: dict
    agent1_result: dict
    agent2_result: dict
    outcome: str
    reason: str
    started_at: str
```

## Graph Construction
```python
from langgraph.graph import StateGraph, END

def create_duel_graph():
    graph = StateGraph(DuelState)
    graph.add_node("init", init_duel_node)
    graph.add_node("run", run_agents_node)
    graph.add_node("judge", judge_node)
    graph.add_node("score", score_node)
    graph.set_entry_point("init")
    graph.add_edge("init", "run")
    graph.add_edge("run", "judge")
    graph.add_edge("judge", "score")
    graph.add_edge("score", END)
    return graph.compile()
```

## Node Function Pattern
```python
async def run_agents_node(state: DuelState) -> dict:
    # Run both agents concurrently
    r1, r2 = await asyncio.gather(
        run_single_agent(state["agent1_config"], state["task"]),
        run_single_agent(state["agent2_config"], state["task"]),
        return_exceptions=True,
    )
    return {"agent1_result": r1, "agent2_result": r2}
```
