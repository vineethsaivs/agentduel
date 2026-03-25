class AgentDuelError(Exception):
    """Base exception."""
    pass

class TaskNotFoundError(AgentDuelError):
    """Task not found in registry."""
    pass

class TaskValidationError(AgentDuelError):
    """Invalid task definition."""
    pass

class AgentCreationError(AgentDuelError):
    """Failed to create agent."""
    pass

class DuelError(AgentDuelError):
    """Duel execution error."""
    pass

class ScoringError(AgentDuelError):
    """ELO calculation error."""
    pass

class ProviderNotConfiguredError(AgentDuelError):
    """LLM provider API key not set."""
    pass
