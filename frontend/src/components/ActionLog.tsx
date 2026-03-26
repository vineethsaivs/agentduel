import { useEffect, useRef } from "react";
import type { ActionEntry } from "../types";

interface ActionLogProps {
  actions: ActionEntry[];
}

export function ActionLog({ actions }: ActionLogProps) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [actions.length]);

  return (
    <div className="rounded-lg border border-duel-border bg-duel-card overflow-hidden">
      <div className="px-4 py-2 border-b border-duel-border">
        <span className="text-sm font-semibold text-duel-text">Action Log</span>
        <span className="ml-2 text-xs text-duel-muted">({actions.length})</span>
      </div>
      <div className="h-48 overflow-y-auto p-2 font-mono text-xs space-y-1">
        {actions.length === 0 && (
          <p className="text-duel-muted text-center py-4">No actions yet</p>
        )}
        {actions.map((a) => {
          const isAgent1 = a.agent_id.includes("agent1") || a.agent_id.includes("agent-1");
          const color = isAgent1 ? "text-duel-agent1" : "text-duel-agent2";
          const typeStyle =
            a.type === "thinking"
              ? "italic text-duel-muted"
              : a.type === "error"
                ? "text-duel-error"
                : "";

          return (
            <div key={a.id} className={`flex gap-2 ${typeStyle}`}>
              <span className={`shrink-0 ${color}`}>
                [{isAgent1 ? "A1" : "A2"}]
              </span>
              <span className="text-duel-text break-all">{a.description}</span>
            </div>
          );
        })}
        <div ref={bottomRef} />
      </div>
    </div>
  );
}
