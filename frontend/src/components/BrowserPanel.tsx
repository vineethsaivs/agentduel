import { Monitor } from "lucide-react";
import type { AgentConfig, AgentStatus } from "../types";

interface BrowserPanelProps {
  agentConfig: AgentConfig | null;
  screenshot: string | null;
  status: AgentStatus;
  stepsCount: number;
  timeElapsed: number;
  accentColor: string;
}

function formatTime(seconds: number): string {
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}

const statusDot: Record<AgentStatus, string> = {
  idle: "bg-duel-muted",
  running: "bg-green-400 animate-pulse",
  completed: "bg-duel-success",
  failed: "bg-duel-error",
  timeout: "bg-yellow-500",
};

export function BrowserPanel({
  agentConfig,
  screenshot,
  status,
  stepsCount,
  timeElapsed,
  accentColor,
}: BrowserPanelProps) {
  const name = agentConfig?.display_name || agentConfig?.model_name || "No Agent";
  const provider = agentConfig?.provider || "";

  return (
    <div className={`rounded-lg border border-duel-border bg-duel-card overflow-hidden`}>
      {/* Header */}
      <div className={`flex items-center justify-between px-4 py-2 border-b border-duel-border`}>
        <div className="flex items-center gap-2">
          <span className={`w-2 h-2 rounded-full ${statusDot[status]}`} />
          <span className={`font-semibold text-${accentColor}`}>{name}</span>
          {provider && (
            <span className="text-xs text-duel-muted">{provider}</span>
          )}
        </div>
        <span className="text-xs text-duel-muted capitalize">{status}</span>
      </div>

      {/* Browser viewport */}
      <div className="relative aspect-video bg-black/40 flex items-center justify-center">
        {screenshot ? (
          <img
            src={`data:image/png;base64,${screenshot}`}
            alt={`${name} browser`}
            className="w-full h-full object-contain"
          />
        ) : (
          <div className="flex flex-col items-center gap-2 text-duel-muted">
            <Monitor size={48} strokeWidth={1} />
            <span className="text-sm">Waiting for browser...</span>
          </div>
        )}
      </div>

      {/* Footer */}
      <div className="flex items-center justify-between px-4 py-2 text-xs text-duel-muted border-t border-duel-border">
        <span>{stepsCount} steps</span>
        <span>{formatTime(timeElapsed)}</span>
      </div>
    </div>
  );
}
