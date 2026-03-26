import { Play, RefreshCw, Loader2 } from "lucide-react";
import type { DuelStatus } from "../types";

interface ControlBarProps {
  duelStatus: DuelStatus;
  canStart: boolean;
  onStart: () => void;
  onReset: () => void;
  loading: boolean;
}

export function ControlBar({ duelStatus, canStart, onStart, onReset, loading }: ControlBarProps) {
  const isSetup = duelStatus === "pending";
  const isDone = duelStatus === "completed" || duelStatus === "error" || duelStatus === "timeout";

  return (
    <div className="flex items-center justify-center gap-3 py-4">
      {isSetup && (
        <button
          onClick={onStart}
          disabled={!canStart || loading}
          className="flex items-center gap-2 px-6 py-2.5 rounded-lg bg-duel-accent text-white font-semibold
            hover:bg-duel-accent/80 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
        >
          {loading ? (
            <Loader2 size={18} className="animate-spin" />
          ) : (
            <Play size={18} />
          )}
          {loading ? "Starting..." : "Start Duel"}
        </button>
      )}
      {isDone && (
        <button
          onClick={onReset}
          className="flex items-center gap-2 px-6 py-2.5 rounded-lg border border-duel-border
            text-duel-text hover:bg-duel-card transition-colors"
        >
          <RefreshCw size={18} />
          New Duel
        </button>
      )}
      {duelStatus === "running" && (
        <div className="flex items-center gap-2 text-duel-muted text-sm">
          <Loader2 size={16} className="animate-spin" />
          Duel in progress...
        </div>
      )}
    </div>
  );
}
