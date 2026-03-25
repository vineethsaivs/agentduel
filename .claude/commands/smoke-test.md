Do a smoke test of the full system:

1. Check that `pip install -e ".[dev]"` works
2. Check that `python -c "from backend.core.types import DuelStatus; print('Core OK')"` works
3. Check that `python -c "from backend.config.settings import settings; print('Config OK')"` works
4. Check that `python -c "from backend.tasks.registry import TaskRegistry; print('Tasks OK')"` works
5. Check that `pytest tests/ -v --tb=short` passes
6. Report results of each check
