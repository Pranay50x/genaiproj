/**
 * app/metrics/page.tsx
 *
 * Dedicated route (/metrics) rendering ResultMetrics for the latest debate run.
 */

"use client";

import Link from "next/link";
import { useMemo, useSyncExternalStore } from "react";
import { ArrowLeft, BarChart3, Layers, Terminal } from "lucide-react";

import Header from "@/components/Header";
import ResultMetrics from "@/components/ResultMetrics";
import {
  parseMetricsSnapshot,
  readRawMetricsSnapshot,
  subscribeMetricsSnapshot,
} from "@/lib/metricsStorage";

export default function MetricsPage() {
  const isHydrated = useSyncExternalStore(
    () => () => {},
    () => true,
    () => false
  );

  const rawSnapshot = useSyncExternalStore(
    subscribeMetricsSnapshot,
    readRawMetricsSnapshot,
    () => null
  );

  const snapshot = useMemo(() => parseMetricsSnapshot(rawSnapshot), [rawSnapshot]);
  const hasRunData =
    snapshot !== null &&
    (snapshot.transcript.length > 0 || snapshot.finalMatrix !== null);

  return (
    <div className="min-h-screen bg-background text-foreground bg-mesh flex flex-col font-sans">
      <Header isRunning={false} />

      <main className="flex-1 max-w-[1440px] w-full mx-auto px-4 py-7 md:px-8 lg:px-10 space-y-6">
        <div className="flex flex-col gap-4 border-b border-border-subtle pb-6 md:flex-row md:items-end md:justify-between">
          <div>
            <div className="mb-3 flex items-center gap-2 text-[10px] font-semibold uppercase tracking-[0.22em] text-accent">
              <span className="size-1.5 rounded-full bg-accent" />
              Evaluation telemetry
            </div>
            <h2 className="text-3xl font-semibold tracking-[-0.04em] text-foreground md:text-4xl">
              Evaluation &amp; Discussion Metrics
            </h2>
            <p className="mt-2 max-w-xl text-sm leading-6 text-muted">
              Schema validity, hallucination estimates, run-to-run variance, resource cost, and comparative study for the latest architecture debate.
            </p>
          </div>

          <Link
            href="/"
            className="inline-flex items-center gap-2 self-start md:self-auto rounded-lg border border-border bg-surface px-4 py-2 text-xs font-medium text-foreground transition-colors hover:bg-surface-hover"
          >
            <ArrowLeft className="size-3.5" />
            Back to Workspace
          </Link>
        </div>

        {!isHydrated ? (
          <div className="glass-card border border-border-subtle p-8 text-center text-xs text-muted">
            Loading evaluation metrics...
          </div>
        ) : hasRunData && snapshot ? (
          <ResultMetrics
            transcript={snapshot.transcript}
            finalMatrix={snapshot.finalMatrix}
            executionGraphMode={snapshot.executionGraphMode}
            elapsedMs={snapshot.elapsedMs}
            isCompleted={snapshot.isCompleted}
            runId={snapshot.runId}
          />
        ) : (
          <div className="glass-card border border-border-subtle p-10 text-center space-y-4">
            <div className="mx-auto size-11 rounded-xl bg-accent/10 border border-accent/20 flex items-center justify-center">
              <BarChart3 className="size-5 text-accent" />
            </div>
            <div className="space-y-1.5 max-w-md mx-auto">
              <h3 className="text-base font-semibold text-foreground">
                No debate run recorded yet
              </h3>
              <p className="text-xs leading-5 text-muted">
                Run an architecture review in the workspace first, then open Evaluation Metrics to inspect validity rates, variance, and comparative study results.
              </p>
            </div>
            <div>
              <Link
                href="/"
                className="inline-flex items-center gap-2 rounded-lg bg-accent px-4 py-2 text-xs font-semibold text-background transition-opacity hover:opacity-90"
              >
                <ArrowLeft className="size-3.5" />
                Go to Workspace
              </Link>
            </div>
          </div>
        )}
      </main>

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
