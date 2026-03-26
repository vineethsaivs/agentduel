import { useState } from "react";
import { Swords, Trophy } from "lucide-react";
import { useDuel } from "./hooks/useDuel";
import { DuelView } from "./components/DuelView";
import { Leaderboard } from "./components/Leaderboard";

type View = "duel" | "leaderboard";

export default function App() {
  const [view, setView] = useState<View>("duel");
  const {
    state,
    tasks,
    leaderboard,
    loading,
    selectTask,
    setAgent1,
    setAgent2,
    startDuel,
    resetDuel,
    loadLeaderboard,
  } = useDuel();

  return (
    <div className="min-h-screen bg-duel-bg text-duel-text">
      {/* Header */}
      <header className="border-b border-duel-border">
        <div className="max-w-7xl mx-auto px-4 py-3 flex items-center justify-between">
          <h1 className="text-xl font-bold tracking-tight">
            <span className="text-duel-accent">Agent</span>Duel
          </h1>
          <nav className="flex gap-1">
            <button
              onClick={() => setView("duel")}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm transition-colors ${
                view === "duel"
                  ? "bg-duel-accent/20 text-duel-accent"
                  : "text-duel-muted hover:text-duel-text"
              }`}
            >
              <Swords size={14} />
              Arena
            </button>
            <button
              onClick={() => setView("leaderboard")}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm transition-colors ${
                view === "leaderboard"
                  ? "bg-duel-accent/20 text-duel-accent"
                  : "text-duel-muted hover:text-duel-text"
              }`}
            >
              <Trophy size={14} />
              Leaderboard
            </button>
          </nav>
        </div>
      </header>

      {/* Content */}
      <main className="max-w-7xl mx-auto px-4 py-6">
        {view === "duel" && (
          <DuelView
            duelStatus={state.duelStatus}
            tasks={tasks}
            taskId={state.taskId}
            agent1={state.agent1}
            agent2={state.agent2}
            agent1Screenshot={state.agent1Screenshot}
            agent2Screenshot={state.agent2Screenshot}
            agent1Result={state.agent1Result}
            agent2Result={state.agent2Result}
            actions={state.actions}
            result={state.result}
            error={state.error}
            loading={loading}
            onSelectTask={selectTask}
            onSetAgent1={setAgent1}
            onSetAgent2={setAgent2}
            onStart={startDuel}
            onReset={resetDuel}
          />
        )}
        {view === "leaderboard" && (
          <Leaderboard ratings={leaderboard} onRefresh={loadLeaderboard} />
        )}
      </main>
    </div>
  );
}
