---
name: browser-use-patterns
description: browser-use library patterns for this project
---

# browser-use Patterns

## Basic Agent
```python
from browser_use import Agent, Browser
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(model="gpt-4o")
browser = Browser(headless=False)
agent = Agent(task="Your task here", llm=llm, browser=browser)
result = await agent.run()
await browser.close()
```

## Multiple Agents (each needs own browser)
```python
browser1 = Browser(headless=False)
browser2 = Browser(headless=False)
agent1 = Agent(task=task, llm=llm1, browser=browser1)
agent2 = Agent(task=task, llm=llm2, browser=browser2)
result1, result2 = await asyncio.gather(agent1.run(), agent2.run())
```

## Custom Tools
```python
from browser_use import Tools

tools = Tools()

@tools.action(description="Save extracted data")
def save_result(data: str) -> str:
    return f"Saved: {data}"

agent = Agent(task=task, llm=llm, browser=browser, tools=tools)
```

## Supported LLMs
- ChatOpenAI(model="gpt-4o")
- ChatAnthropic(model="claude-sonnet-4-20250514")
- ChatGoogleGenerativeAI(model="gemini-2.5-flash")
