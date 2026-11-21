/**
 * components/ControlBar.tsx
 *
 * Debate settings control bar:
 *   - Max rounds slider (1 to 5)
 *   - Execution mode selector (Parallel Fan-out vs Sequential Turn-based)
 *   - Analysis scope dropdown
 *   - Include Judge toggle
 *   - Action buttons (Start Debate, Cancel, Reset)
 */

"use client";

import {
  RotateCcw,
  Square,
  SlidersHorizontal,
  Bot,
  Zap,
  Split,
  ListOrdered,
} from "lucide-react";
import type { AnalysisScope, DebateMode, ExecutionGraphMode } from "@/types/debate";

interface ControlBarProps {
  maxRounds: number;
  onMaxRoundsChange: (r: number) => void;
  mode: DebateMode;
  onModeChange: (m: DebateMode) => void;
  scope: AnalysisScope;
  onScopeChange: (s: AnalysisScope) => void;
  includeJudge: boolean;
  onIncludeJudgeChange: (j: boolean) => void;
  executionGraphMode: ExecutionGraphMode;
  onExecutionGraphModeChange: (mode: ExecutionGraphMode) => void;
  isRunning: boolean;
  canStart: boolean;
  onStart: () => void;
  onReset: () => void;
  onCancel: () => void;
}

const SCOPE_OPTIONS: { label: string; value: AnalysisScope }[] = [
  { label: "Full Multi-Objective (All Pillars)", value: "full" },
  { label: "Cost vs. Security Priority", value: "cost_vs_security" },
  { label: "Cost vs. Scalability Priority", value: "cost_vs_scalability" },
  { label: "Security vs. Scalability Priority", value: "security_vs_scalability" },
];

export default function ControlBar({
  maxRounds,
  onMaxRoundsChange,
  mode,
  onModeChange,
  scope,
  onScopeChange,
  includeJudge,
  onIncludeJudgeChange,
  executionGraphMode,
  onExecutionGraphModeChange,
  isRunning,
  canStart,
  onStart,
  onReset,
  onCancel,
}: ControlBarProps) {
  return (
    <div className="glass-card flex flex-col gap-6 p-5 md:p-6">
      <div className="flex items-start justify-between border-b border-border-subtle pb-5">
        <div>
          <div className="mb-2 flex items-center gap-2 text-[10px] font-semibold uppercase tracking-[0.18em] text-accent">
            <SlidersHorizontal className="size-3.5" />
            Run parameters
          </div>
          <h3 className="text-lg font-semibold tracking-tight text-foreground">Debate engine configuration</h3>
          <p className="mt-1 text-xs leading-5 text-muted">Tune the panel before starting a review.</p>
        </div>
        <span className="rounded border border-border px-2 py-1 font-mono text-[10px] text-muted">CONFIG</span>
      </div>

      <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
        {/* Max Rounds Slider */}
        <div className="flex flex-col gap-2 rounded-lg border border-border-subtle bg-background/40 p-4">
          <div className="flex items-center justify-between text-xs font-medium">
            <span className="text-muted">Review depth</span>
            <span className="font-mono text-accent font-semibold px-2 py-0.5 rounded bg-accent/10 border border-accent/20">
              {maxRounds} {maxRounds === 1 ? "round" : "rounds"}
            </span>
          </div>
          <input
            type="range"
            min={1}
            max={5}
            step={1}
            value={maxRounds}
            disabled={isRunning}
            onChange={(e) => onMaxRoundsChange(Number(e.target.value))}
            className="w-full accent-accent cursor-pointer disabled:opacity-50"
          />
          <div className="flex justify-between text-[10px] text-muted font-mono">
            <span>1</span>
            <span>2</span>
            <span>3 (Standard)</span>
            <span>4</span>
            <span>5 (Deep)</span>
          </div>
        </div>

        {/* Execution Mode */}
        <div className="flex flex-col gap-2 rounded-lg border border-border-subtle bg-background/40 p-4">
          <span className="text-xs font-medium text-muted">Panel orchestration</span>
          <div className="grid grid-cols-2 gap-1.5 p-1 rounded-xl bg-black/40 border border-border">
            <button
              type="button"
              disabled={isRunning}
              onClick={() => onModeChange("parallel")}
              className={`
                flex items-center justify-center gap-1.5 py-1.5 rounded-lg text-xs font-medium transition-all
                ${
                  mode === "parallel"
                    ? "bg-accent/20 text-accent border border-accent/30 shadow-sm"
                    : "text-muted hover:text-foreground hover:bg-white/5"
                }
                ${isRunning ? "opacity-50 cursor-not-allowed" : "cursor-pointer"}
              `}
            >
              <Split className="w-3.5 h-3.5" />
              Parallel
            </button>
            <button
              type="button"
              disabled={isRunning}
              onClick={() => onModeChange("sequential")}
              className={`
                flex items-center justify-center gap-1.5 py-1.5 rounded-lg text-xs font-medium transition-all
                ${
                  mode === "sequential"
                    ? "bg-accent/20 text-accent border border-accent/30 shadow-sm"
                    : "text-muted hover:text-foreground hover:bg-white/5"
                }
                ${isRunning ? "opacity-50 cursor-not-allowed" : "cursor-pointer"}
              `}
            >
              <ListOrdered className="w-3.5 h-3.5" />
              Sequential
            </button>
          </div>
        </div>

        {/* Execution Graph */}
        <div className="flex flex-col gap-2 rounded-lg border border-border-subtle bg-background/40 p-4">
          <div className="flex items-center justify-between text-xs font-medium">
            <span className="text-muted">Execution graph</span>
            <span className="rounded bg-accent/10 border border-accent/20 px-2 py-0.5 font-mono text-[10px] font-semibold text-accent">
              {executionGraphMode === "with_dag" ? "WITH DAG" : "WITHOUT DAG"}
            </span>
          </div>
          <input
            type="range"
            min={0}
            max={1}
            step={1}
            value={executionGraphMode === "with_dag" ? 1 : 0}
            disabled={isRunning}
            onChange={(event) =>
              onExecutionGraphModeChange(event.target.value === "1" ? "with_dag" : "without_dag")
            }
            className="w-full accent-accent cursor-pointer disabled:opacity-50"
            aria-label="Execution graph mode"
          />
          <div className="flex justify-between text-[10px] text-muted font-mono">
            <span>Without DAG</span>
            <span>With DAG</span>
          </div>
        </div>

        {/* Analysis Scope */}
        <div className="flex flex-col gap-2 rounded-lg border border-border-subtle bg-background/40 p-4">
          <label htmlFor="analysis-scope" className="text-xs font-medium text-muted">
            Decision lens
          </label>
          <select
            id="analysis-scope"
            disabled={isRunning}
            value={scope}
            onChange={(e) => onScopeChange(e.target.value as AnalysisScope)}
            className="h-[38px] rounded-xl bg-black/40 border border-border px-3 text-xs text-foreground focus:outline-none focus:border-accent disabled:opacity-50 cursor-pointer"
          >
            {SCOPE_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value} className="bg-zinc-900 text-foreground">
                {opt.label}
              </option>
            ))}
          </select>
        </div>

        {/* Include Judge Toggle */}
        <div className="flex flex-col justify-center gap-2 rounded-lg border border-border-subtle bg-background/40 p-4">
          <span className="text-xs font-medium text-muted">Synthesis pass</span>
          <label className="flex items-center gap-3 cursor-pointer select-none">
            <input
              type="checkbox"
              checked={includeJudge}
              disabled={isRunning}
              onChange={(e) => onIncludeJudgeChange(e.target.checked)}
              className="sr-only peer"
            />
            <div className="w-10 h-5 bg-border-subtle peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-4 after:w-4 after:transition-all peer-checked:bg-agent-judge relative" />
            <div className="flex items-center gap-1 text-xs font-medium text-foreground">
              <Bot className="w-3.5 h-3.5 text-agent-judge" />
              Gemini Judge
            </div>
          </label>
        </div>
      </div>

      {/* Action Buttons Row */}
      <div className="flex flex-col-reverse items-stretch justify-between gap-3 border-t border-border-subtle pt-5 sm:flex-row sm:items-center">
        <button
          type="button"
          onClick={onReset}
          disabled={isRunning}
          className="h-10 inline-flex items-center justify-center gap-2 px-4 rounded-xl border border-border text-xs font-medium text-muted hover:text-foreground hover:bg-white/5 transition-all disabled:opacity-40 cursor-pointer"
        >
          <RotateCcw className="w-3.5 h-3.5" />
          <span>Reset</span>
        </button>

        {isRunning ? (
          <button
            type="button"
            onClick={onCancel}
            className="h-10 inline-flex items-center justify-center gap-2 px-5 rounded-xl bg-agent-security/20 border border-agent-security/40 text-xs font-semibold text-agent-security hover:bg-agent-security/30 transition-all cursor-pointer shadow-lg shadow-agent-security/10"
          >
            <Square className="w-3.5 h-3.5 fill-current" />
            <span>Stop Debate</span>
          </button>
        ) : (
          <button
            type="button"
            onClick={onStart}
            disabled={!canStart}
            className={`
              h-10 inline-flex items-center justify-center gap-2 px-6 rounded-xl text-xs font-semibold transition-all
              ${
                canStart
                  ? "bg-accent text-background hover:bg-accent/90 shadow-lg shadow-accent/20 cursor-pointer font-bold"
                  : "bg-border-subtle text-muted border border-border cursor-not-allowed opacity-50"
              }
            `}
          >
            <Zap className="w-4 h-4 fill-current" />
            <span>Initiate Autonomous Debate</span>
          </button>
        )}
      </div>
    </div>
  );
}
