// String union types matching backend enums
export type DuelStatus = "pending" | "running" | "completed" | "error" | "timeout";
export type AgentStatus = "idle" | "running" | "completed" | "failed" | "timeout";
export type DuelOutcome = "agent_1_win" | "agent_2_win" | "draw" | "both_failed";
export type TaskDifficulty = "easy" | "medium" | "hard";

export interface TaskDefinition {
  id: string;
  name: string;
  description: string;
  start_url: string;
  time_limit: number;
  success_criteria: Record<string, unknown>;
  difficulty: TaskDifficulty;
  tags: string[];
}

export interface AgentConfig {
  agent_id: string;
  model_name: string;
  provider: string;
  display_name: string;
}

export interface DuelRequest {
  task_id: string;
  agent1: AgentConfig;
  agent2: AgentConfig;
  custom_task?: string;
  custom_url?: string;
}

export interface AgentResult {
  agent_id: string;
  status: AgentStatus;
  result: Record<string, unknown>;
  steps_taken: number;
  time_elapsed: number;
  error?: string;
}

export interface DuelResult {
  duel_id: string;
  task_id: string;
  agent1_result: AgentResult;
  agent2_result: AgentResult;
  outcome: DuelOutcome;
  reason: string;
  started_at: string;
  completed_at?: string;
}

export interface EloRating {
  model_name: string;
  provider: string;
  rating: number;
  wins: number;
  losses: number;
  draws: number;
  total_duels: number;
}

export interface WSMessage {
  type: string;
  data: Record<string, unknown>;
}

// Frontend-only types
export interface ActionEntry {
  id: string;
  agent_id: string;
  timestamp: number;
  type: string;
  description: string;
}
