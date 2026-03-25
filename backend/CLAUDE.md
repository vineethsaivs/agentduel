# Backend Module

Python 3.11+ async codebase.

## Import Rules
- Core types: `from backend.core.types import DuelStatus, AgentConfig, TaskDefinition`
- Events: `from backend.core.events import event_bus`
- Settings: `from backend.config.settings import settings`
- NEVER do `from backend.core.types import *`
- Use relative imports within a subpackage
- Use absolute imports across subpackages

## Async Rules
- Every function that touches I/O MUST be async
- Use `asyncio.create_task()` for concurrent agent execution
- Always handle `asyncio.CancelledError` in long-running loops
- Use `asyncio.gather()` to run both agents in parallel during a duel

## Error Handling
- Catch specific exceptions from backend.core.exceptions
- Log with `loguru.logger`, never print()
- Re-raise unknown exceptions
