import { useReducer, useCallback, useEffect, useState } from "react";
import type {
  DuelStatus,
  AgentConfig,
  AgentResult,
  DuelResult,
  TaskDefinition,
  EloRating,
  WSMessage,
  ActionEntry,
} from "../types";
import * as api from "../lib/api";
import { useWebSocket } from "./useWebSocket";

// --- State ---

interface DuelState {
  duelId: string | null;
  duelStatus: DuelStatus;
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
}

const initialState: DuelState = {
  duelId: null,
  duelStatus: "pending",
  taskId: null,
  agent1: null,
  agent2: null,
  agent1Screenshot: null,
  agent2Screenshot: null,
  agent1Result: null,
  agent2Result: null,
  actions: [],
  result: null,
  error: null,
};

// --- Actions ---

type DuelAction =
  | { type: "SET_TASK"; taskId: string }
  | { type: "SET_AGENT1"; config: AgentConfig }
  | { type: "SET_AGENT2"; config: AgentConfig }
  | { type: "DUEL_STARTED"; duelId: string }
  | { type: "SCREENSHOT"; agent_id: string; data: string }
  | { type: "ACTION"; entry: ActionEntry }
  | { type: "STATUS_UPDATE"; agent_id: string; status: AgentResult }
  | { type: "DUEL_RESULT"; result: DuelResult }
  | { type: "ERROR"; message: string }
  | { type: "RESET" };

const MAX_ACTIONS = 200;

function duelReducer(state: DuelState, action: DuelAction): DuelState {
  switch (action.type) {
    case "SET_TASK":
      return { ...state, taskId: action.taskId };
    case "SET_AGENT1":
      return { ...state, agent1: action.config };
    case "SET_AGENT2":
      return { ...state, agent2: action.config };
    case "DUEL_STARTED":
      return {
        ...state,
        duelId: action.duelId,
        duelStatus: "running",
        actions: [],
        agent1Screenshot: null,
        agent2Screenshot: null,
        agent1Result: null,
        agent2Result: null,
        result: null,
        error: null,
      };
    case "SCREENSHOT": {
      if (state.agent1 && action.agent_id === state.agent1.agent_id) {
        return { ...state, agent1Screenshot: action.data };
      }
      if (state.agent2 && action.agent_id === state.agent2.agent_id) {
        return { ...state, agent2Screenshot: action.data };
      }
      return state;
    }
    case "ACTION": {
      const actions =
        state.actions.length >= MAX_ACTIONS
          ? [...state.actions.slice(1), action.entry]
          : [...state.actions, action.entry];
      return { ...state, actions };
    }
    case "STATUS_UPDATE": {
      if (state.agent1 && action.agent_id === state.agent1.agent_id) {
        return { ...state, agent1Result: action.status };
      }
      if (state.agent2 && action.agent_id === state.agent2.agent_id) {
        return { ...state, agent2Result: action.status };
      }
      return state;
    }
    case "DUEL_RESULT":
      return {
        ...state,
        result: action.result,
        duelStatus: "completed",
        agent1Result: action.result.agent1_result,
        agent2Result: action.result.agent2_result,
      };
    case "ERROR":
      return { ...state, error: action.message, duelStatus: "error" };
    case "RESET":
      return {
        ...initialState,
        taskId: state.taskId,
        agent1: state.agent1,
        agent2: state.agent2,
      };
    default:
      return state;
  }
}

// --- Hook ---

export function useDuel() {
  const [state, dispatch] = useReducer(duelReducer, initialState);
  const [tasks, setTasks] = useState<TaskDefinition[]>([]);
  const [leaderboard, setLeaderboard] = useState<EloRating[]>([]);
  const [loading, setLoading] = useState(false);

  // Load tasks on mount
  useEffect(() => {
    api.getTasks().then(setTasks).catch(() => {});
  }, []);

  // WebSocket message handler
  const handleWsMessage = useCallback((msg: WSMessage) => {
    const d = msg.data;
    switch (msg.type) {
      case "screenshot":
        dispatch({
          type: "SCREENSHOT",
          agent_id: d.agent_id as string,
          data: d.screenshot as string,
        });
        break;
      case "action":
      case "thinking":
        dispatch({
          type: "ACTION",
          entry: {
            id: crypto.randomUUID(),
            agent_id: d.agent_id as string,
            timestamp: Date.now(),
            type: msg.type,
            description: d.description as string,
          },
        });
        break;
      case "status":
        dispatch({
          type: "STATUS_UPDATE",
          agent_id: d.agent_id as string,
          status: d as unknown as AgentResult,
        });
        break;
      case "duel_result":
        dispatch({
          type: "DUEL_RESULT",
          result: d as unknown as DuelResult,
        });
        break;
      case "error":
        dispatch({
          type: "ERROR",
          message: (d.message as string) || "Unknown error",
        });
        break;
    }
  }, []);

  useWebSocket(state.duelId, handleWsMessage);

  const selectTask = useCallback((taskId: string) => {
    dispatch({ type: "SET_TASK", taskId });
  }, []);

  const setAgent1 = useCallback((config: AgentConfig) => {
    dispatch({ type: "SET_AGENT1", config });
  }, []);

  const setAgent2 = useCallback((config: AgentConfig) => {
    dispatch({ type: "SET_AGENT2", config });
  }, []);

  const startDuel = useCallback(async () => {
    if (!state.taskId || !state.agent1 || !state.agent2) return;
    setLoading(true);
    try {
      const { duel_id } = await api.startDuel({
        task_id: state.taskId,
        agent1: state.agent1,
        agent2: state.agent2,
      });
      dispatch({ type: "DUEL_STARTED", duelId: duel_id });
    } catch (err) {
      dispatch({
        type: "ERROR",
        message: err instanceof Error ? err.message : "Failed to start duel",
      });
    } finally {
      setLoading(false);
    }
  }, [state.taskId, state.agent1, state.agent2]);

  const resetDuel = useCallback(() => {
    dispatch({ type: "RESET" });
  }, []);

  const loadLeaderboard = useCallback(async () => {
    try {
      const data = await api.getLeaderboard();
      setLeaderboard(data);
    } catch {
      // silently fail
    }
  }, []);

  return {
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
  };
}
