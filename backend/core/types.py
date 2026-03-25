from __future__ import annotations
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field
from datetime import datetime


class DuelStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    ERROR = "error"
    TIMEOUT = "timeout"


class AgentStatus(str, Enum):
    IDLE = "idle"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMEOUT = "timeout"


class DuelOutcome(str, Enum):
    AGENT_1_WIN = "agent_1_win"
    AGENT_2_WIN = "agent_2_win"
    DRAW = "draw"
    BOTH_FAILED = "both_failed"


class TaskDifficulty(str, Enum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class SuccessCriteriaType(str, Enum):
    EXTRACTION = "extraction"
    NAVIGATION = "navigation"
    FORM_FILL = "form_fill"
    COMPARISON = "comparison"


class TaskDefinition(BaseModel):
    id: str
    name: str
    description: str
    start_url: str
    time_limit: int = 120
    success_criteria: dict[str, Any] = Field(default_factory=dict)
    difficulty: TaskDifficulty = TaskDifficulty.MEDIUM
    tags: list[str] = Field(default_factory=list)


class AgentConfig(BaseModel):
    agent_id: str
    model_name: str
    provider: str  # "openai", "anthropic", "google"
    display_name: str = ""


class DuelRequest(BaseModel):
    task_id: str
    agent1: AgentConfig
    agent2: AgentConfig
    custom_task: str | None = None
    custom_url: str | None = None


class AgentResult(BaseModel):
    agent_id: str
    status: AgentStatus = AgentStatus.IDLE
    result: dict[str, Any] = Field(default_factory=dict)
    steps_taken: int = 0
    time_elapsed: float = 0.0
    error: str | None = None


class DuelResult(BaseModel):
    duel_id: str
    task_id: str
    agent1_result: AgentResult
    agent2_result: AgentResult
    outcome: DuelOutcome
    reason: str = ""
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: datetime | None = None


class EloRating(BaseModel):
    model_name: str
    provider: str
    rating: float = 1200.0
    wins: int = 0
    losses: int = 0
    draws: int = 0
    total_duels: int = 0


class WSMessage(BaseModel):
    type: str
    data: dict[str, Any] = Field(default_factory=dict)


class TaskResult(BaseModel):
    success: bool
    extracted_data: dict[str, Any] = Field(default_factory=dict)
    completion_time: float
    steps_taken: int
    error: str | None = None


class DuelSummary(BaseModel):
    duel_id: str
    task_name: str
    agent1_name: str
    agent2_name: str
    outcome: DuelOutcome
    agent1_time: float
    agent2_time: float
    timestamp: datetime = Field(default_factory=datetime.utcnow)
