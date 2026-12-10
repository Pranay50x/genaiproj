/**
 * lib/metricsStorage.ts
 *
 * Client-side persistence helpers for sharing the latest debate run metrics
 * snapshot between the main workspace (`/`) and the dedicated `/metrics` route.
 */

import type {
  DebateTranscriptEntry,
  ExecutionGraphMode,
  JudgeOutput,
} from "@/types/debate";

export interface MetricsSnapshot {
  runId: string;
  transcript: DebateTranscriptEntry[];
  finalMatrix: JudgeOutput | null;
  executionGraphMode: ExecutionGraphMode;
  elapsedMs: number;
  isCompleted: boolean;
  updatedAt: number;
}

const METRICS_SNAPSHOT_KEY = "mace-latest-metrics-snapshot";
const METRICS_EVENT_NAME = "mace-metrics-snapshot-changed";

export function saveMetricsSnapshot(snapshot: MetricsSnapshot): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(METRICS_SNAPSHOT_KEY, JSON.stringify(snapshot));
    window.dispatchEvent(new Event(METRICS_EVENT_NAME));
  } catch {
    // Ignore storage quota or private-browsing errors
  }
}

export function clearMetricsSnapshot(): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.removeItem(METRICS_SNAPSHOT_KEY);
    window.dispatchEvent(new Event(METRICS_EVENT_NAME));
  } catch {
    // Ignore storage errors
  }
}

export function readRawMetricsSnapshot(): string | null {
  if (typeof window === "undefined") return null;
  try {
    return window.localStorage.getItem(METRICS_SNAPSHOT_KEY);
  } catch {
    return null;
  }
}

export function parseMetricsSnapshot(raw: string | null): MetricsSnapshot | null {
  if (!raw) return null;
  try {
    const parsed = JSON.parse(raw) as Partial<MetricsSnapshot>;
    if (!parsed || !Array.isArray(parsed.transcript)) {
      return null;
    }
    return {
      runId: typeof parsed.runId === "string" ? parsed.runId : "latest",
      transcript: parsed.transcript,
      finalMatrix: parsed.finalMatrix ?? null,
      executionGraphMode:
        parsed.executionGraphMode === "without_dag" ? "without_dag" : "with_dag",
      elapsedMs: typeof parsed.elapsedMs === "number" ? parsed.elapsedMs : 0,
      isCompleted: Boolean(parsed.isCompleted),
      updatedAt: typeof parsed.updatedAt === "number" ? parsed.updatedAt : 0,
    };
  } catch {
    return null;
  }
}

export function subscribeMetricsSnapshot(onStoreChange: () => void): () => void {
  if (typeof window === "undefined") {
    return () => {};
  }
  const handler = () => onStoreChange();
  window.addEventListener("storage", handler);
  window.addEventListener(METRICS_EVENT_NAME, handler);
  return () => {
    window.removeEventListener("storage", handler);
    window.removeEventListener(METRICS_EVENT_NAME, handler);
  };
}
