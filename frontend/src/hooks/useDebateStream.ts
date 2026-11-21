/**
 * hooks/useDebateStream.ts
 *
 * React hook for managing the debate SSE stream.
 * Dispatches events into a DebateUIState via useReducer.
 */

"use client";

import { useCallback, useReducer, useRef } from "react";

import { streamDebate } from "@/lib/api";
import type {
  AgentNodeState,
  AgentRole,
  DebateMode,
  DebateRequest,
  DebateResponse,
  DebateStreamEvent,
  DebateTranscriptEntry,
  DebateUIState,
  InputFormat,
} from "@/types/debate";

// ---------------------------------------------------------------------------
// Agent metadata
// ---------------------------------------------------------------------------

const AGENT_NODES: AgentNodeState[] = [
  { role: "cost_optimist", status: "idle", label: "Cost Optimist" },
  { role: "security_paranoid", status: "idle", label: "Security Paranoid" },
  { role: "scalability_realist", status: "idle", label: "Scalability Realist" },
  { role: "judge", status: "idle", label: "Judge (Gemini)" },
];

// ---------------------------------------------------------------------------
// Reducer
// ---------------------------------------------------------------------------

type Action =
  | { type: "RESET" }
  | { type: "START"; maxRounds: number }
  | { type: "ROUND_STARTED"; round: number }
  | { type: "NODE_STARTED"; nodeName: string }
  | { type: "NODE_COMPLETED"; nodeName: string; content?: string; round?: number }
  | { type: "JUDGE_STARTED" }
  | { type: "JUDGE_COMPLETED" }
  | { type: "COMPLETED"; response: DebateResponse; elapsedMs: number }
  | { type: "ERROR"; error: string }
  | { type: "ADD_TRANSCRIPT"; entry: DebateTranscriptEntry };

const initialState: DebateUIState = {
  phase: "idle",
  currentRound: 0,
  maxRounds: 3,
  startedAt: null,
  elapsedMs: 0,
  nodes: AGENT_NODES.map((n) => ({ ...n })),
  transcript: [],
  finalMatrix: null,
  error: null,
};

function mapNodeNameToRole(nodeName: string): AgentRole | null {
  const mapping: Record<string, AgentRole> = {
    cost_optimist: "cost_optimist",
    security_paranoid: "security_paranoid",
    scalability_realist: "scalability_realist",
    judge: "judge",
  };
  return mapping[nodeName] || null;
}

function updateNodeStatus(
  nodes: AgentNodeState[],
  role: AgentRole,
  status: AgentNodeState["status"]
): AgentNodeState[] {
  return nodes.map((n) => (n.role === role ? { ...n, status } : n));
}

function debateReducer(state: DebateUIState, action: Action): DebateUIState {
  switch (action.type) {
    case "RESET":
      return {
        ...initialState,
        nodes: AGENT_NODES.map((n) => ({ ...n })),
      };

    case "START":
      return {
        ...state,
        phase: "running",
        currentRound: 0,
        maxRounds: action.maxRounds,
        startedAt: Date.now(),
        elapsedMs: 0,
        transcript: [],
        finalMatrix: null,
        error: null,
        nodes: AGENT_NODES.map((n) => ({ ...n })),
      };

    case "ROUND_STARTED":
      return {
        ...state,
        currentRound: action.round,
        // Reset debater nodes to idle for the new round
        nodes: state.nodes.map((n) =>
          n.role !== "judge" ? { ...n, status: "idle" } : n
        ),
      };

    case "NODE_STARTED": {
      const role = mapNodeNameToRole(action.nodeName);
      if (!role) return state;
      return {
        ...state,
        nodes: updateNodeStatus(state.nodes, role, "active"),
      };
    }

    case "NODE_COMPLETED": {
      const role = mapNodeNameToRole(action.nodeName);
      if (!role) return state;
      const newState = {
        ...state,
        nodes: updateNodeStatus(state.nodes, role, "completed"),
      };
      // If content was provided, add transcript entry
      if (action.content) {
        newState.transcript = [
          ...state.transcript,
          {
            agent_id: action.nodeName,
            round_number: action.round || state.currentRound,
            content: action.content,
            is_valid: true,
          },
        ];
      }
      return newState;
    }

    case "JUDGE_STARTED":
      return {
        ...state,
        nodes: updateNodeStatus(state.nodes, "judge", "active"),
      };

    case "JUDGE_COMPLETED":
      return {
        ...state,
        nodes: updateNodeStatus(state.nodes, "judge", "completed"),
      };

    case "COMPLETED": {
      const response = action.response;
      return {
        ...state,
        phase: "completed",
        currentRound: response.total_rounds || state.maxRounds,
        elapsedMs: action.elapsedMs,
        transcript: response.transcript || state.transcript,
        finalMatrix: response.final_matrix || null,
        nodes: state.nodes.map((n) => ({ ...n, status: "completed" as const })),
      };
    }

    case "ADD_TRANSCRIPT":
      return {
        ...state,
        transcript: [...state.transcript, action.entry],
      };

    case "ERROR":
      return {
        ...state,
        phase: "error",
        error: action.error,
      };

    default:
      return state;
  }
}

// ---------------------------------------------------------------------------
// Hook
// ---------------------------------------------------------------------------

export function useDebateStream() {
  const [state, dispatch] = useReducer(debateReducer, initialState);
  const abortRef = useRef<AbortController | null>(null);

  const startDebate = useCallback(
    async (params: {
      description: string;
      inputFormat: InputFormat;
      maxRounds: number;
      mode: DebateMode;
      includeJudge: boolean;
    }) => {
      // Cancel any existing stream
      abortRef.current?.abort();
      const controller = new AbortController();
      abortRef.current = controller;
      const runStartedAt = Date.now();

      const request: DebateRequest = {
        description: params.description,
        input_format: params.inputFormat,
        analysis_scope: "full",
        max_rounds: params.maxRounds,
        mode: params.mode,
        include_judge: params.includeJudge,
      };

      dispatch({ type: "START", maxRounds: params.maxRounds });

      const handleEvent = (event: DebateStreamEvent) => {
        switch (event.event_type) {
          case "round_started":
            dispatch({
              type: "ROUND_STARTED",
              round: event.round_number || 1,
            });
            break;

          case "node_started":
            if (event.node_name) {
              dispatch({ type: "NODE_STARTED", nodeName: event.node_name });
            }
            break;

          case "node_completed":
            if (event.node_name) {
              dispatch({
                type: "NODE_COMPLETED",
                nodeName: event.node_name,
                content: event.data?.content as string | undefined,
                round: event.round_number || undefined,
              });
            }
            break;

          case "judge_started":
            dispatch({ type: "JUDGE_STARTED" });
            break;

          case "judge_completed":
            dispatch({ type: "JUDGE_COMPLETED" });
            break;

          case "debate_completed": {
            const response = event.data as unknown as DebateResponse;
            dispatch({
              type: "COMPLETED",
              response,
              elapsedMs: Date.now() - runStartedAt,
            });
            break;
          }

          case "error":
            dispatch({
              type: "ERROR",
              error: (event.data?.detail as string) || "Unknown error",
            });
            break;
        }
      };

      try {
        await streamDebate(
          request,
          handleEvent,
          (err) => dispatch({ type: "ERROR", error: err.message }),
          controller.signal
        );
      } catch (err: unknown) {
        if (err instanceof Error && err.name !== "AbortError") {
          dispatch({ type: "ERROR", error: err.message });
        }
      }
    },
    []
  );

  const reset = useCallback(() => {
    abortRef.current?.abort();
    dispatch({ type: "RESET" });
  }, []);

  const cancel = useCallback(() => {
    abortRef.current?.abort();
    dispatch({ type: "ERROR", error: "Debate cancelled by user." });
  }, []);

  return {
    state,
    startDebate,
    reset,
    cancel,
  };
}
