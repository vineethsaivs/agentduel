Run type checking:

```bash
cd /path/to/agentduel
mypy backend/ --ignore-missing-imports --no-error-summary 2>&1
```

Fix any type errors. Use proper type hints — don't add `# type: ignore`.
