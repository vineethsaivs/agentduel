import type { DuelStatus, AgentConfig, AgentResult, TaskDefinition, ActionEntry, DuelResult } from "../types";
import { TaskPicker } from "./TaskPicker";
import { AgentPicker } from "./AgentPicker";
import { ControlBar } from "./ControlBar";
import { BrowserPanel } from "./BrowserPanel";
import { ActionLog } from "./ActionLog";
import { StatsBar } from "./StatsBar";

interface DuelViewProps {
  duelStatus: DuelStatus;
  tasks: TaskDefinition[];
  taskId: string | null;
  agent1: AgentConfig | null;
  agent2: AgentConfig | null;
  agent1Screenshot: string | null;
  agent2Screenshot: string | null;
  agent1Result: AgentResult | null;
  agent2Result: AgentResult | null;
  actions: ActionEntry[];
  result: DuelResult | null;
  error: string | null;
  loading: boolean;
  onSelectTask: (id: string) => void;
  onSetAgent1: (config: AgentConfig) => void;
  onSetAgent2: (config: AgentConfig) => void;
  onStart: () => void;
  onReset: () => void;
}

const outcomeLabel: Record<string, string> = {
  agent_1_win: "Agent 1 Wins!",
  agent_2_win: "Agent 2 Wins!",
  draw: "It's a Draw!",
  both_failed: "Both Failed",
};

const outcomeStyle: Record<string, string> = {
  agent_1_win: "text-duel-agent1",
  agent_2_win: "text-duel-agent2",
  draw: "text-duel-accent",
  both_failed: "text-duel-error",
};

export function DuelView({
  duelStatus,
  tasks,
  taskId,
  agent1,
  agent2,
  agent1Screenshot,
  agent2Screenshot,
  agent1Result,
  agent2Result,
  actions,
  result,
  error,
  loading,
  onSelectTask,
  onSetAgent1,
  onSetAgent2,
  onStart,
  onReset,
}: DuelViewProps) {
  const isSetup = duelStatus === "pending";
  const isActive = duelStatus === "running" || duelStatus === "completed" || duelStatus === "error" || duelStatus === "timeout";
  const canStart = !!taskId && !!agent1 && !!agent2;
  const selectedTask = tasks.find((t) => t.id === taskId);

  return (
    <div className="space-y-4">
      {/* Setup Phase */}
      {isSetup && (
        <>
          <TaskPicker
            tasks={tasks}
            selectedTaskId={taskId}
            onSelect={onSelectTask}
            disabled={false}
          />
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <AgentPicker
              label="Agent 1"
              config={agent1}
              onChange={onSetAgent1}
              accentColor="duel-agent1"
              disabled={false}
            />
            <AgentPicker
              label="Agent 2"
              config={agent2}
              onChange={onSetAgent2}
              accentColor="duel-agent2"
              disabled={false}
            />
          </div>
          <ControlBar
            duelStatus={duelStatus}
            canStart={canStart}
            onStart={onStart}
            onReset={onReset}
            loading={loading}
          />
        </>
      )}

      {/* Active Phase (running / completed / error) */}
      {isActive && (
        <>
          {/* Outcome banner */}
          {result && (
            <div className="rounded-lg border border-duel-border bg-duel-card p-4 text-center">
              <p className={`text-2xl font-bold ${outcomeStyle[result.outcome] || "text-duel-text"}`}>
                {outcomeLabel[result.outcome] || result.outcome}
              </p>
              {result.reason && (
                <p className="text-sm text-duel-muted mt-1">{result.reason}</p>
              )}
            </div>
          )}

          {/* Error banner */}
          {error && !result && (
            <div className="rounded-lg border border-duel-error/50 bg-duel-error/10 p-3 text-center">
              <p className="text-sm text-duel-error">{error}</p>
            </div>
          )}

          <StatsBar
            agent1Result={agent1Result}
            agent2Result={agent2Result}
            duelStatus={duelStatus}
            timeLimit={selectedTask?.time_limit || 120}
          />

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <BrowserPanel
              agentConfig={agent1}
              screenshot={agent1Screenshot}
              status={agent1Result?.status || "running"}
              stepsCount={agent1Result?.steps_taken || 0}
              timeElapsed={agent1Result?.time_elapsed || 0}
              accentColor="duel-agent1"
            />
            <BrowserPanel
              agentConfig={agent2}
              screenshot={agent2Screenshot}
              status={agent2Result?.status || "running"}
              stepsCount={agent2Result?.steps_taken || 0}
              timeElapsed={agent2Result?.time_elapsed || 0}
              accentColor="duel-agent2"
            />
          </div>

          <ActionLog actions={actions} />

          <ControlBar
            duelStatus={duelStatus}
            canStart={false}
            onStart={onStart}
            onReset={onReset}
            loading={loading}
          />
        </>
      )}
    </div>
  );
}
