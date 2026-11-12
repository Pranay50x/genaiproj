/**
 * lib/api.ts
 *
 * API client for the MACE backend.
 * Uses native fetch + ReadableStream for SSE consumption.
 */

import type { DebateRequest, DebateStreamEvent, DebateTranscriptEntry, JudgeOutput } from "@/types/debate";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// ---------------------------------------------------------------------------
// POST /debate/run — One-shot full debate execution
// ---------------------------------------------------------------------------

export async function runDebate(request: DebateRequest) {
  const res = await fetch(`${API_BASE}/debate/run`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });

  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(
      (body as Record<string, string>).detail ||
        `Debate failed with status ${res.status}`
    );
  }

  return res.json();
}

// ---------------------------------------------------------------------------
// POST /debate/stream — SSE Streaming via fetch + ReadableStream
// ---------------------------------------------------------------------------

export async function streamDebate(
  request: DebateRequest,
  onEvent: (event: DebateStreamEvent) => void,
  onError?: (error: Error) => void,
  signal?: AbortSignal
): Promise<void> {
  const res = await fetch(`${API_BASE}/debate/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
    signal,
  });

  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    const err = new Error(
      (body as Record<string, string>).detail ||
        `Stream failed with status ${res.status}`
    );
    onError?.(err);
    throw err;
  }

  const reader = res.body?.getReader();
  if (!reader) {
    throw new Error("No response body");
  }

  const decoder = new TextDecoder();
  let buffer = "";

  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });

      // Parse SSE events from the buffer
      // SSE format: "event: <type>\ndata: <json>\n\n"
      const parts = buffer.split("\n\n");
      // Keep the last part as it may be incomplete
      buffer = parts.pop() || "";

      for (const part of parts) {
        if (!part.trim()) continue;

        const lines = part.split("\n");
        let dataLine = "";

        for (const line of lines) {
          if (line.startsWith("data: ")) {
            dataLine = line.slice(6);
          }
        }

        if (dataLine) {
          try {
            const event = JSON.parse(dataLine) as DebateStreamEvent;
            onEvent(event);
          } catch {
            // Skip malformed events
          }
        }
      }
    }
  } finally {
    reader.releaseLock();
  }
}

// ---------------------------------------------------------------------------
// POST /debate/verify — Audit & Verification API
// ---------------------------------------------------------------------------

export async function verifyDebate(params: {
  transcript: DebateTranscriptEntry[];
  finalMatrix: JudgeOutput | null;
  weights?: { cost: number; security: number; scalability: number };
}) {
  const res = await fetch(`${API_BASE}/debate/verify`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      transcript: params.transcript,
      final_matrix: params.finalMatrix,
      weights: params.weights,
    }),
  });

  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(
      (body as Record<string, string>).detail ||
        `Verification failed with status ${res.status}`
    );
  }

  return res.json();
}
