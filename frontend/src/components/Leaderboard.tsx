import { useEffect } from "react";
import { Trophy, RefreshCw } from "lucide-react";
import type { EloRating } from "../types";

interface LeaderboardProps {
  ratings: EloRating[];
  onRefresh: () => void;
}

const rankIcon = (i: number) => {
  if (i === 0) return <Trophy size={14} className="text-yellow-400" />;
  if (i === 1) return <Trophy size={14} className="text-gray-400" />;
  if (i === 2) return <Trophy size={14} className="text-amber-700" />;
  return <span className="text-xs text-duel-muted w-3.5 text-center">{i + 1}</span>;
};

function ratingColor(rating: number): string {
  if (rating >= 1400) return "text-green-400";
  if (rating >= 1200) return "text-duel-text";
  return "text-duel-error";
}

export function Leaderboard({ ratings, onRefresh }: LeaderboardProps) {
  useEffect(() => {
    onRefresh();
  }, [onRefresh]);

  const sorted = [...ratings].sort((a, b) => b.rating - a.rating);

  return (
    <div className="rounded-lg border border-duel-border bg-duel-card overflow-hidden">
      <div className="flex items-center justify-between px-4 py-3 border-b border-duel-border">
        <div className="flex items-center gap-2">
          <Trophy size={16} className="text-duel-accent" />
          <span className="font-semibold text-duel-text">Leaderboard</span>
        </div>
        <button
          onClick={onRefresh}
          className="text-duel-muted hover:text-duel-text transition-colors"
        >
          <RefreshCw size={14} />
        </button>
      </div>

      {sorted.length === 0 ? (
        <p className="text-duel-muted text-sm text-center py-8">
          No ratings yet. Run some duels first!
        </p>
      ) : (
        <table className="w-full text-sm">
          <thead>
            <tr className="text-xs text-duel-muted border-b border-duel-border">
              <th className="px-4 py-2 text-left w-12">#</th>
              <th className="px-4 py-2 text-left">Model</th>
              <th className="px-4 py-2 text-left">Provider</th>
              <th className="px-4 py-2 text-right">Rating</th>
              <th className="px-4 py-2 text-center">W/L/D</th>
              <th className="px-4 py-2 text-right">Duels</th>
            </tr>
          </thead>
          <tbody>
            {sorted.map((r, i) => (
              <tr
                key={`${r.model_name}-${r.provider}`}
                className="border-b border-duel-border/50 hover:bg-duel-border/20 transition-colors"
              >
                <td className="px-4 py-2">{rankIcon(i)}</td>
                <td className="px-4 py-2 font-medium text-duel-text">{r.model_name}</td>
                <td className="px-4 py-2 text-duel-muted">{r.provider}</td>
                <td className={`px-4 py-2 text-right font-mono font-semibold ${ratingColor(r.rating)}`}>
                  {Math.round(r.rating)}
                </td>
                <td className="px-4 py-2 text-center text-duel-muted">
                  <span className="text-green-400">{r.wins}</span>
                  {" / "}
                  <span className="text-red-400">{r.losses}</span>
                  {" / "}
                  <span>{r.draws}</span>
                </td>
                <td className="px-4 py-2 text-right text-duel-muted">{r.total_duels}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
