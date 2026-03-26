import type { AgentConfig } from "../types";

interface AgentPickerProps {
  label: string;
  config: AgentConfig | null;
  onChange: (config: AgentConfig) => void;
  accentColor: string;
  disabled: boolean;
}

interface ModelOption {
  model_name: string;
  provider: string;
  display_name: string;
}

const MODELS: ModelOption[] = [
  { model_name: "gpt-4o", provider: "openai", display_name: "GPT-4o" },
  { model_name: "gpt-4o-mini", provider: "openai", display_name: "GPT-4o Mini" },
  { model_name: "claude-sonnet-4-20250514", provider: "anthropic", display_name: "Claude Sonnet" },
  { model_name: "gemini-2.0-flash", provider: "google", display_name: "Gemini Flash" },
];

export function AgentPicker({ label, config, onChange, accentColor, disabled }: AgentPickerProps) {
  const handleSelect = (model: ModelOption) => {
    onChange({
      agent_id: `${label.toLowerCase().replace(/\s+/g, "-")}-${model.model_name}`,
      model_name: model.model_name,
      provider: model.provider,
      display_name: model.display_name,
    });
  };

  return (
    <div>
      <h3 className={`text-sm font-semibold mb-3 text-${accentColor}`}>{label}</h3>
      <div className="grid grid-cols-2 gap-2">
        {MODELS.map((model) => {
          const selected = config?.model_name === model.model_name;
          return (
            <button
              key={model.model_name}
              disabled={disabled}
              onClick={() => handleSelect(model)}
              className={`p-2 rounded-lg border text-left transition-colors ${
                selected
                  ? `border-${accentColor} bg-${accentColor}/10`
                  : "border-duel-border bg-duel-card hover:border-duel-muted"
              } ${disabled ? "opacity-50 cursor-not-allowed" : "cursor-pointer"}`}
            >
              <span className="text-sm font-medium text-duel-text block">{model.display_name}</span>
              <span className="text-[10px] text-duel-muted">{model.provider}</span>
            </button>
          );
        })}
      </div>
    </div>
  );
}
