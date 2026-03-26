import type { TaskDefinition, DuelRequest, DuelResult, EloRating } from "../types";

class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const text = await res.text().catch(() => res.statusText);
    throw new ApiError(res.status, text);
  }
  return res.json() as Promise<T>;
}

export function getTasks(): Promise<TaskDefinition[]> {
  return apiFetch<TaskDefinition[]>("/api/tasks");
}

export function getTask(id: string): Promise<TaskDefinition> {
  return apiFetch<TaskDefinition>(`/api/tasks/${id}`);
}

export function startDuel(req: DuelRequest): Promise<{ duel_id: string }> {
  return apiFetch<{ duel_id: string }>("/api/duels/start", {
    method: "POST",
    body: JSON.stringify(req),
  });
}

export function getDuelStatus(id: string): Promise<DuelResult> {
  return apiFetch<DuelResult>(`/api/duels/${id}`);
}

export function getDuelHistory(limit = 20): Promise<DuelResult[]> {
  return apiFetch<DuelResult[]>(`/api/duels/history?limit=${limit}`);
}

export function getLeaderboard(): Promise<EloRating[]> {
  return apiFetch<EloRating[]>("/api/leaderboard");
}
