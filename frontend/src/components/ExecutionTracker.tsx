/**
 * components/ExecutionTracker.tsx
 *
 * Visual graph of agent nodes + round progress.
 * Nodes light up and pulse as SSE events arrive.
 */

"use client";

import { ArrowRight, RotateCcw } from "lucide-react";

import AgentNode from "@/components/AgentNode";
import type { DebateUIState } from "@/types/debate";

interface ExecutionTrackerProps {
  state: DebateUIState;
}

export default function ExecutionTracker({ state }: ExecutionTrackerProps) {
  const debaters = state.nodes.filter((n) => n.role !== "judge");
  const judgeNode = state.nodes.find((n) => n.role === "judge");
  const isRunning = state.phase === "running";
  const isCompleted = state.phase === "completed";

  return (
    <div className="glass-card p-6 space-y-6">
      {/* Section Header */}
      <div className="flex items-center justify-between">
        <h2 className="text-base font-semibold text-foreground flex items-center gap-2">
          <RotateCcw
            className={`w-4 h-4 text-accent ${isRunning ? "animate-spin" : ""}`}
          />
          Execution Tracker
        </h2>
        {state.phase !== "idle" && (
          <div className="flex items-center gap-2 text-sm">
            <span className="text-muted">Round</span>
            <span className="font-mono text-accent font-semibold">
              {state.currentRound}
            </span>
            <span className="text-muted">/</span>
            <span className="font-mono text-muted">{state.maxRounds}</span>
          </div>
        )}
      </div>

      {/* Progress Bar */}
      {state.phase !== "idle" && (
        <div className="w-full h-1.5 rounded-full bg-border-subtle overflow-hidden">
          <div
            className="h-full rounded-full bg-gradient-to-r from-accent to-agent-cost transition-all duration-700 ease-out"
            style={{
              width: isCompleted
                ? "100%"
                : `${((state.currentRound - 1) / state.maxRounds) * 100 + (isRunning ? 10 : 0)}%`,
            }}
          />
        </div>
      )}

      {/* Agent Nodes Grid */}
      <div className="space-y-4">
        {/* Debater Row */}
        <div className="grid grid-cols-3 gap-4">
          {debaters.map((node) => (
            <AgentNode
              key={node.role}
              role={node.role}
              label={node.label}
              status={node.status}
            />
          ))}
        </div>

        {/* Arrow to Judge */}
        <div className="flex justify-center">
          <ArrowRight
            className={`w-5 h-5 rotate-90 transition-colors duration-500 ${
              judgeNode?.status === "active" || judgeNode?.status === "completed"
                ? "text-agent-judge"
                : "text-border"
            }`}
          />
        </div>

        {/* Judge Node */}
        {judgeNode && (
          <div className="flex justify-center">
            <div className="w-full max-w-xs">
              <AgentNode
                role={judgeNode.role}
                label={judgeNode.label}
                status={judgeNode.status}
              />
            </div>
          </div>
        )}
      </div>

      {/* Idle State */}
      {state.phase === "idle" && (
        <p className="text-center text-sm text-muted py-4">
          Submit an architecture to begin the debate
        </p>
      )}
    </div>
  );
}
