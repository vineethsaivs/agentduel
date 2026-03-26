import type { TaskDefinition } from "../types";

interface TaskPickerProps {
  tasks: TaskDefinition[];
  selectedTaskId: string | null;
  onSelect: (id: string) => void;
  disabled: boolean;
}

const difficultyColor: Record<string, string> = {
  easy: "bg-green-900/50 text-green-400",
  medium: "bg-yellow-900/50 text-yellow-400",
  hard: "bg-red-900/50 text-red-400",
};

export function TaskPicker({ tasks, selectedTaskId, onSelect, disabled }: TaskPickerProps) {
  return (
    <div>
      <h3 className="text-sm font-semibold text-duel-text mb-3">Select Task</h3>
      {tasks.length === 0 && (
        <p className="text-duel-muted text-sm">No tasks available. Start the backend to load tasks.</p>
      )}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
        {tasks.map((task) => {
          const selected = task.id === selectedTaskId;
          return (
            <button
              key={task.id}
              disabled={disabled}
              onClick={() => onSelect(task.id)}
              className={`text-left p-3 rounded-lg border transition-colors ${
                selected
                  ? "border-duel-accent bg-duel-accent/10"
                  : "border-duel-border bg-duel-card hover:border-duel-muted"
              } ${disabled ? "opacity-50 cursor-not-allowed" : "cursor-pointer"}`}
            >
              <div className="flex items-start justify-between gap-2 mb-1">
                <span className="font-medium text-sm text-duel-text">{task.name}</span>
                <span className={`text-[10px] px-1.5 py-0.5 rounded ${difficultyColor[task.difficulty] || ""}`}>
                  {task.difficulty}
                </span>
              </div>
              <p className="text-xs text-duel-muted line-clamp-2 mb-2">{task.description}</p>
              <div className="flex items-center gap-2 flex-wrap">
                {task.tags.map((tag) => (
                  <span key={tag} className="text-[10px] px-1.5 py-0.5 rounded bg-duel-border text-duel-muted">
                    {tag}
                  </span>
                ))}
                <span className="text-[10px] text-duel-muted ml-auto">{task.time_limit}s</span>
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
}
