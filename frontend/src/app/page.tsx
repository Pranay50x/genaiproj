/**
 * app/page.tsx
 *
 * MACE — Multi-Agent Consensus & Argumentation Engine
 * Main Interactive Frontend Dashboard
 */

"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { AlertCircle, ArrowRight, ArrowUpRight, BarChart3, Layers, Terminal } from "lucide-react";

import Header from "@/components/Header";
import InputPanel, { EXAMPLE_ARCHITECTURES } from "@/components/InputPanel";
import ControlBar from "@/components/ControlBar";
import ExecutionTracker from "@/components/ExecutionTracker";
import TranscriptFeed from "@/components/TranscriptFeed";
import TradeOffMatrix from "@/components/TradeOffMatrix";
import VerificationPanel from "@/components/VerificationPanel";
import { useDebateStream } from "@/hooks/useDebateStream";
import { clearMetricsSnapshot, saveMetricsSnapshot } from "@/lib/metricsStorage";
import type { AnalysisScope, DebateMode, ExecutionGraphMode, InputFormat } from "@/types/debate";

export default function Home() {
  // Input configuration state
  const [description, setDescription] = useState<string>(
    EXAMPLE_ARCHITECTURES[0].content
  );
  const [format, setFormat] = useState<InputFormat>("mermaid");
  const [maxRounds, setMaxRounds] = useState<number>(3);
  const [mode, setMode] = useState<DebateMode>("parallel");
  const [scope, setScope] = useState<AnalysisScope>("full");
  const [includeJudge, setIncludeJudge] = useState<boolean>(true);
  const [executionGraphMode, setExecutionGraphMode] =
    useState<ExecutionGraphMode>("with_dag");

  // SSE debate stream hook
  const { state, startDebate, reset, cancel } = useDebateStream();

  useEffect(() => {
    if (state.transcript.length === 0 && state.finalMatrix === null) {
      return;
    }
    saveMetricsSnapshot({
      runId: state.startedAt ? String(state.startedAt) : "latest",
      transcript: state.transcript,
      finalMatrix: state.finalMatrix,
      executionGraphMode,
      elapsedMs: state.elapsedMs,
      isCompleted: state.phase === "completed",
      updatedAt: Date.now(),
    });
  }, [
    executionGraphMode,
    state.elapsedMs,
    state.finalMatrix,
    state.phase,
    state.startedAt,
    state.transcript,
  ]);

  const isRunning = state.phase === "running";
  const canStart = description.trim().length > 10 && !isRunning;

  const handleReset = () => {
    clearMetricsSnapshot();
    reset();
  };

  const handleStart = () => {
    if (!canStart) return;
    startDebate({
      description,
      inputFormat: format,
      maxRounds,
      mode,
      includeJudge,
    });
  };

  return (
    <div className="min-h-screen bg-background text-foreground bg-mesh flex flex-col font-sans">
      {/* Top Header */}
      <Header isRunning={isRunning} />

      <main className="flex-1 max-w-[1440px] w-full mx-auto px-4 py-7 md:px-8 lg:px-10">
        <div className="mb-8 flex flex-col gap-5 border-b border-border-subtle pb-7 md:flex-row md:items-end md:justify-between">
          <div className="max-w-2xl">
            <div className="mb-3 flex items-center gap-2 text-[10px] font-semibold uppercase tracking-[0.22em] text-accent">
              <span className="size-1.5 rounded-full bg-accent" />
              Architecture review workspace
            </div>
            <h2 className="text-3xl font-semibold tracking-[-0.04em] text-foreground md:text-4xl">
              Stress-test your system design.
            </h2>
            <p className="mt-3 max-w-xl text-sm leading-6 text-muted">
              Give three specialized reviewers the same architecture and get a structured, evidence-led decision before you ship.
            </p>
          </div>
          <div className="flex items-center gap-2 text-xs text-muted">
            <span className="rounded-full border border-border px-3 py-1.5">v1.0 / workspace</span>
            <span className="rounded-full border border-border px-3 py-1.5">SSE connected</span>
          </div>
        </div>
        {/* Error Alert Banner */}
        {state.error && (
          <div className="p-4 rounded-xl bg-agent-security-bg border border-agent-security/40 text-agent-security flex items-start justify-between gap-3 animate-fade-in-up">
            <div className="flex items-start gap-2.5">
              <AlertCircle className="w-5 h-5 shrink-0 mt-0.5" />
              <div>
                <span className="font-semibold text-xs block">
                  Debate Execution Alert
                </span>
                <p className="text-xs text-foreground/90 mt-0.5">{state.error}</p>
              </div>
            </div>
            <button
              type="button"
              onClick={reset}
              className="text-xs underline hover:opacity-80 shrink-0 font-medium cursor-pointer"
            >
              Dismiss
            </button>
          </div>
        )}

        <div className="mb-4 flex items-center justify-between">
          <div>
            <p className="text-[10px] font-semibold uppercase tracking-[0.2em] text-muted">01 / Define the brief</p>
            <p className="mt-1 text-xs text-muted">Describe the system you want the panel to challenge.</p>
          </div>
          <ArrowUpRight className="hidden size-4 text-muted md:block" />
        </div>

        <div className="grid grid-cols-1 items-start gap-5 lg:grid-cols-12">
          {/* Left Column (5 cols on lg) */}
          <div className="lg:col-span-5 space-y-6">
            <InputPanel
              value={description}
              onChange={setDescription}
              format={format}
              onFormatChange={setFormat}
              disabled={isRunning}
            />

            <ControlBar
              maxRounds={maxRounds}
              onMaxRoundsChange={setMaxRounds}
              mode={mode}
              onModeChange={setMode}
              scope={scope}
              onScopeChange={setScope}
              includeJudge={includeJudge}
              onIncludeJudgeChange={setIncludeJudge}
              executionGraphMode={executionGraphMode}
              onExecutionGraphModeChange={setExecutionGraphMode}
              isRunning={isRunning}
              canStart={canStart}
              onStart={handleStart}
              onReset={handleReset}
              onCancel={cancel}
            />
          </div>

          {/* Right Column (7 cols on lg) */}
          <div className="lg:col-span-7 space-y-6">
            <ExecutionTracker state={state} />
            <TranscriptFeed
              entries={state.transcript}
              isRunning={isRunning}
            />
          </div>
        </div>

        {/* Bottom Section: Judge Synthesis & Trade-Off Matrix */}
        {state.finalMatrix && (
          <section className="pt-4 space-y-6">
            <TradeOffMatrix matrix={state.finalMatrix} />
            <VerificationPanel
              transcript={state.transcript}
              finalMatrix={state.finalMatrix}
            />
            <div className="glass-card border border-border-subtle px-6 py-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
              <div className="flex items-center gap-3">
                <div className="size-9 rounded-xl bg-accent/10 border border-accent/20 flex items-center justify-center shrink-0">
                  <BarChart3 className="size-4 text-accent" />
                </div>
                <div>
                  <h3 className="text-sm font-bold text-foreground">
                    Evaluation &amp; Discussion Metrics
                  </h3>
                  <p className="text-xs text-muted mt-0.5">
                    Inspect schema validity, hallucination rate, run-to-run variance, resource cost, and comparative study on a dedicated view.
                  </p>
                </div>
              </div>
              <Link
                href="/metrics"
                className="inline-flex items-center justify-center gap-2 rounded-lg bg-accent px-4 py-2.5 text-xs font-semibold text-background transition-opacity hover:opacity-90 shrink-0"
              >
                View Evaluation Metrics
                <ArrowRight className="size-3.5" />
              </Link>
            </div>
          </section>
        )}

        {/* Live Verification during debate stream before judge */}
        {!state.finalMatrix && state.transcript.length > 0 && (
          <section className="pt-4 space-y-6">
            <VerificationPanel
              transcript={state.transcript}
              finalMatrix={null}
            />
            <div className="glass-card border border-border-subtle px-6 py-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
              <div className="flex items-center gap-3">
                <BarChart3 className="size-4 text-accent shrink-0" />
                <p className="text-xs text-muted">
                  Live run telemetry is being recorded — open the metrics page to inspect evaluation metrics.
                </p>
              </div>
              <Link
                href="/metrics"
                className="inline-flex items-center justify-center gap-2 rounded-lg border border-border bg-surface px-3.5 py-2 text-xs font-medium text-foreground transition-colors hover:bg-surface-hover shrink-0"
              >
                View Metrics
                <ArrowRight className="size-3.5" />
              </Link>
            </div>
          </section>
        )}
      </main>

      {/* Footer */}
      <footer className="border-t border-border/40 py-6 px-6 text-center text-xs text-muted">
        <div className="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <Terminal className="w-4 h-4 text-accent" />
            <span>MACE v1.0 • Autonomous Multi-Agent Consensus Engine</span>
          </div>
          <div className="flex items-center gap-4 text-muted/80">
            <span className="flex items-center gap-1">
              <Layers className="w-3.5 h-3.5" />
              LangGraph + Groq + Gemini
            </span>
            <span>FastAPI SSE Backend</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
