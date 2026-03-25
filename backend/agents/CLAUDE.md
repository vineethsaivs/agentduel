# Agent Wrappers

browser-use agent wrappers for multiple LLM providers.

## Key Pattern
```python
from browser_use import Agent, Browser
from langchain_openai import ChatOpenAI

async def create_agent(task: str, model: str, provider: str) -> Agent:
    llm = get_llm(model, provider)  # factory function
    browser = Browser(headless=settings.browser_headless)
    return Agent(task=task, llm=llm, browser=browser)
```

## Supported Providers
- openai: ChatOpenAI (gpt-4o, gpt-4o-mini, gpt-4.1-nano)
- anthropic: ChatAnthropic (claude-sonnet-4-20250514)
- google: ChatGoogleGenerativeAI (gemini-2.5-flash)

## IMPORTANT: Each agent gets its OWN Browser instance — never share browsers between agents.
## IMPORTANT: Use callbacks to emit events to the EventBus for WebSocket streaming.
