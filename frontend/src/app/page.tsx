/**
 * app/page.tsx
 *
 * MACE — Multi-Agent Consensus & Argumentation Engine
 * Main Interactive Frontend Dashboard
 */

"use client";

import { useState } from "react";
import { AlertCircle, Terminal, Layers } from "lucide-react";

import Header from "@/components/Header";
import InputPanel, { EXAMPLE_ARCHITECTURES } from "@/components/InputPanel";
import ControlBar from "@/components/ControlBar";
import ExecutionTracker from "@/components/ExecutionTracker";
import TranscriptFeed from "@/components/TranscriptFeed";
import TradeOffMatrix from "@/components/TradeOffMatrix";
import { useDebateStream } from "@/hooks/useDebateStream";
import type { AnalysisScope, DebateMode, InputFormat } from "@/types/debate";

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

  // SSE debate stream hook
  const { state, startDebate, reset, cancel } = useDebateStream();

  const isRunning = state.phase === "running";
  const canStart = description.trim().length > 10 && !isRunning;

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

      {/* Main Dashboard Container */}
      <main className="flex-1 max-w-7xl w-full mx-auto p-4 md:p-6 lg:p-8 space-y-6">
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

        {/* Top Grid: Input & Controls on Left, Visual Execution on Right */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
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
              isRunning={isRunning}
              canStart={canStart}
              onStart={handleStart}
              onReset={reset}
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
          <section className="pt-4">
            <TradeOffMatrix matrix={state.finalMatrix} />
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
