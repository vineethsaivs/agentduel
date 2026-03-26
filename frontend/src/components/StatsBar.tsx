import type { AgentResult, DuelStatus } from "../types";

interface StatsBarProps {
  agent1Result: AgentResult | null;
  agent2Result: AgentResult | null;
  duelStatus: DuelStatus;
  timeLimit: number;
}

function formatTime(seconds: number): string {
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}

const statusBadge: Record<string, string> = {
  idle: "bg-duel-border text-duel-muted",
  running: "bg-blue-900/50 text-blue-400",
  completed: "bg-green-900/50 text-green-400",
  failed: "bg-red-900/50 text-red-400",
  timeout: "bg-yellow-900/50 text-yellow-400",
};

function AgentStats({
  result,
  label,
  color,
}: {
  result: AgentResult | null;
  label: string;
  color: string;
}) {
  if (!result) {
    return (
      <div className="flex-1 text-center">
        <span className={`text-xs font-semibold text-${color}`}>{label}</span>
        <p className="text-duel-muted text-xs mt-1">Waiting...</p>
      </div>
    );
  }
  return (
    <div className="flex-1 text-center">
      <span className={`text-xs font-semibold text-${color}`}>{label}</span>
      <div className="flex items-center justify-center gap-3 mt-1">
        <span className="text-xs text-duel-text">{result.steps_taken} steps</span>
        <span className="text-xs text-duel-text">{formatTime(result.time_elapsed)}</span>
        <span className={`text-[10px] px-1.5 py-0.5 rounded ${statusBadge[result.status] || ""}`}>
          {result.status}
        </span>
      </div>
    </div>
  );
}

export function StatsBar({ agent1Result, agent2Result, duelStatus, timeLimit }: StatsBarProps) {
  const maxTime = Math.max(agent1Result?.time_elapsed || 0, agent2Result?.time_elapsed || 0);
  const progress = timeLimit > 0 ? Math.min((maxTime / timeLimit) * 100, 100) : 0;

  return (
    <div className="rounded-lg border border-duel-border bg-duel-card p-3">
      <div className="flex items-center gap-4">
        <AgentStats result={agent1Result} label="Agent 1" color="duel-agent1" />
        <div className="flex flex-col items-center">
          <span className="text-[10px] text-duel-muted uppercase tracking-wider">
            {duelStatus}
          </span>
          <span className="text-xs text-duel-muted">{formatTime(maxTime)} / {formatTime(timeLimit)}</span>
        </div>
        <AgentStats result={agent2Result} label="Agent 2" color="duel-agent2" />
      </div>
      {duelStatus === "running" && (
        <div className="mt-2 h-1 bg-duel-border rounded-full overflow-hidden">
          <div
            className="h-full bg-duel-accent transition-all duration-500"
            style={{ width: `${progress}%` }}
          />
        </div>
      )}
    </div>
  );
}
