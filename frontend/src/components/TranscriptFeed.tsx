/**
 * components/TranscriptFeed.tsx
 *
 * Real-time debate transcript feed:
 *   - Live stream display as SSE events arrive
 *   - Filter by agent persona (All, Cost, Security, Scalability, Judge)
 *   - Rich structured card rendering (arguments, claims, evidence, critiques)
 *   - Auto-scroll with smart user-scroll detection
 *   - Markdown rendering for model output via react-markdown
 */

"use client";

import { useEffect, useMemo, useRef, useState, type ComponentPropsWithoutRef } from "react";
import ReactMarkdown from "react-markdown";
import {
  MessageSquare,
  DollarSign,
  Shield,
  Scale,
  Gavel,
  ArrowDown,
  Filter,
  AlertTriangle,
  CheckCircle2,
  Sparkles,
} from "lucide-react";
import type { DebateTranscriptEntry } from "@/types/debate";

interface TranscriptFeedProps {
  entries: DebateTranscriptEntry[];
  isRunning: boolean;
}

const ROLE_META: Record<
  string,
  {
    name: string;
    icon: React.ComponentType<{ className?: string }>;
    color: string;
    badgeBg: string;
    borderColor: string;
  }
> = {
  cost_optimist: {
    name: "Cost Optimist",
    icon: DollarSign,
    color: "text-agent-cost",
    badgeBg: "bg-agent-cost-bg",
    borderColor: "border-agent-cost/30",
  },
  security_paranoid: {
    name: "Security Paranoid",
    icon: Shield,
    color: "text-agent-security",
    badgeBg: "bg-agent-security-bg",
    borderColor: "border-agent-security/30",
  },
  scalability_realist: {
    name: "Scalability Realist",
    icon: Scale,
    color: "text-agent-scalability",
    badgeBg: "bg-agent-scalability-bg",
    borderColor: "border-agent-scalability/30",
  },
  judge: {
    name: "Pareto Judge",
    icon: Gavel,
    color: "text-agent-judge",
    badgeBg: "bg-agent-judge-bg",
    borderColor: "border-agent-judge/30",
  },
};

/**
 * Strip emoji characters from text to keep the transcript clean and professional.
 * Covers Unicode emoji blocks, variation selectors, ZWJ sequences, and regional indicators.
 */
function stripEmojis(text: string): string {
  return text
    .replace(
      /(\u00a9|\u00ae|[\u2000-\u3300]|\ud83c[\ud000-\udfff]|\ud83d[\ud000-\udfff]|\ud83e[\ud000-\udfff]|[\u200d\ufe0f])/g,
      ""
    )
    .replace(/\s{2,}/g, " ")
    .trim();
}

/**
 * Custom renderers for ReactMarkdown to match the transcript design system.
 */
const markdownComponents = {
  p: (props: ComponentPropsWithoutRef<"p">) => (
    <p className="text-foreground/90 leading-relaxed mb-2 last:mb-0" {...props} />
  ),
  strong: (props: ComponentPropsWithoutRef<"strong">) => (
    <strong className="font-semibold text-foreground" {...props} />
  ),
  em: (props: ComponentPropsWithoutRef<"em">) => (
    <em className="italic text-foreground/80" {...props} />
  ),
  ul: (props: ComponentPropsWithoutRef<"ul">) => (
    <ul className="list-disc list-inside space-y-1 ml-1 mb-2 last:mb-0" {...props} />
  ),
  ol: (props: ComponentPropsWithoutRef<"ol">) => (
    <ol className="list-decimal list-inside space-y-1 ml-1 mb-2 last:mb-0" {...props} />
  ),
  li: (props: ComponentPropsWithoutRef<"li">) => (
    <li className="text-foreground/90 leading-relaxed" {...props} />
  ),
  h1: (props: ComponentPropsWithoutRef<"h1">) => (
    <h1 className="text-sm font-bold text-foreground mt-3 mb-1.5 first:mt-0" {...props} />
  ),
  h2: (props: ComponentPropsWithoutRef<"h2">) => (
    <h2 className="text-[13px] font-bold text-foreground mt-3 mb-1.5 first:mt-0" {...props} />
  ),
  h3: (props: ComponentPropsWithoutRef<"h3">) => (
    <h3 className="text-xs font-semibold text-foreground mt-2 mb-1 first:mt-0" {...props} />
  ),
  code: (props: ComponentPropsWithoutRef<"code">) => (
    <code className="font-mono text-[11px] px-1.5 py-0.5 rounded bg-border-subtle text-accent" {...props} />
  ),
  blockquote: (props: ComponentPropsWithoutRef<"blockquote">) => (
    <blockquote className="border-l-2 border-accent/40 pl-3 my-2 text-foreground/70 italic" {...props} />
  ),
  hr: () => <hr className="border-border/40 my-3" />,
};

export default function TranscriptFeed({ entries, isRunning }: TranscriptFeedProps) {
  const [activeFilter, setActiveFilter] = useState<string>("all");
  const bottomRef = useRef<HTMLDivElement | null>(null);
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [autoScroll, setAutoScroll] = useState(true);

  // Filter entries
  const filteredEntries = useMemo(() => {
    if (activeFilter === "all") return entries;
    return entries.filter((e) => e.agent_id.toLowerCase().includes(activeFilter));
  }, [entries, activeFilter]);

  // Handle scroll detection
  const handleScroll = () => {
    if (!containerRef.current) return;
    const { scrollTop, scrollHeight, clientHeight } = containerRef.current;
    const isAtBottom = scrollHeight - scrollTop - clientHeight < 40;
    setAutoScroll(isAtBottom);
  };

  // Auto-scroll when new entries arrive
  useEffect(() => {
    if (autoScroll && bottomRef.current) {
      bottomRef.current.scrollIntoView({ behavior: "smooth" });
    }
  }, [entries, autoScroll]);

  const scrollToBottom = () => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
    setAutoScroll(true);
  };

  return (
    <div className="glass-card p-6 flex flex-col h-[560px] relative">
      {/* Feed Header */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border/40 pb-4 mb-3">
        <div className="flex items-center gap-2">
          <MessageSquare className="w-4 h-4 text-accent" />
          <h2 className="text-base font-semibold text-foreground">
            Live Debate Transcript
          </h2>
          {isRunning && (
            <span className="flex items-center gap-1.5 px-2 py-0.5 rounded-full bg-accent/15 border border-accent/30 text-[10px] font-medium text-accent">
              <span className="w-1.5 h-1.5 rounded-full bg-accent animate-ping" />
              Streaming
            </span>
          )}
        </div>

        {/* Filter Pills */}
        <div className="flex items-center gap-1 overflow-x-auto text-xs">
          <Filter className="w-3.5 h-3.5 text-muted mr-1" />
          <button
            type="button"
            onClick={() => setActiveFilter("all")}
            className={`px-2.5 py-1 rounded-lg font-medium transition-all cursor-pointer ${
              activeFilter === "all"
                ? "bg-accent/20 text-accent border border-accent/30"
                : "text-muted hover:text-foreground"
            }`}
          >
            All ({entries.length})
          </button>
          <button
            type="button"
            onClick={() => setActiveFilter("cost")}
            className={`px-2.5 py-1 rounded-lg font-medium transition-all cursor-pointer ${
              activeFilter === "cost"
                ? "bg-agent-cost-bg text-agent-cost border border-agent-cost/30"
                : "text-muted hover:text-foreground"
            }`}
          >
            Cost
          </button>
          <button
            type="button"
            onClick={() => setActiveFilter("security")}
            className={`px-2.5 py-1 rounded-lg font-medium transition-all cursor-pointer ${
              activeFilter === "security"
                ? "bg-agent-security-bg text-agent-security border border-agent-security/30"
                : "text-muted hover:text-foreground"
            }`}
          >
            Security
          </button>
          <button
            type="button"
            onClick={() => setActiveFilter("scalability")}
            className={`px-2.5 py-1 rounded-lg font-medium transition-all cursor-pointer ${
              activeFilter === "scalability"
                ? "bg-agent-scalability-bg text-agent-scalability border border-agent-scalability/30"
                : "text-muted hover:text-foreground"
            }`}
          >
            Scalability
          </button>
          <button
            type="button"
            onClick={() => setActiveFilter("judge")}
            className={`px-2.5 py-1 rounded-lg font-medium transition-all cursor-pointer ${
              activeFilter === "judge"
                ? "bg-agent-judge-bg text-agent-judge border border-agent-judge/30"
                : "text-muted hover:text-foreground"
            }`}
          >
            Judge
          </button>
        </div>
      </div>

      {/* Transcript Scroll Area */}
      <div
        ref={containerRef}
        onScroll={handleScroll}
        className="flex-1 overflow-y-auto space-y-4 pr-1.5 focus:outline-none"
      >
        {filteredEntries.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center text-center p-8 text-muted">
            <Sparkles className="w-8 h-8 text-muted/50 mb-3" />
            <p className="text-sm font-medium">No debate arguments recorded yet.</p>
            <p className="text-xs text-muted/70 max-w-xs mt-1">
              Select or enter an architecture description and click &ldquo;Initiate Autonomous Debate&rdquo;.
            </p>
          </div>
        ) : (
          filteredEntries.map((entry, idx) => {
            const roleKey = entry.agent_id.toLowerCase();
            const meta =
              ROLE_META[roleKey] ||
              (roleKey.includes("cost")
                ? ROLE_META.cost_optimist
                : roleKey.includes("sec")
                ? ROLE_META.security_paranoid
                : roleKey.includes("scal")
                ? ROLE_META.scalability_realist
                : roleKey.includes("judge")
                ? ROLE_META.judge
                : {
                    name: entry.agent_id,
                    icon: MessageSquare,
                    color: "text-foreground",
                    badgeBg: "bg-surface-hover",
                    borderColor: "border-border",
                  });

            const Icon = meta.icon;

            return (
              <div
                key={`${entry.agent_id}-${entry.round_number}-${idx}`}
                className={`
                  p-4 rounded-xl border bg-black/30 transition-all animate-fade-in-up
                  ${meta.borderColor}
                `}
              >
                {/* Agent Header */}
                <div className="flex items-center justify-between mb-2.5">
                  <div className="flex items-center gap-2">
                    <div
                      className={`w-7 h-7 rounded-lg flex items-center justify-center ${meta.badgeBg} ${meta.color} border ${meta.borderColor}`}
                    >
                      <Icon className="w-4 h-4" />
                    </div>
                    <span className={`text-xs font-semibold ${meta.color}`}>
                      {meta.name}
                    </span>
                    <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-border-subtle text-muted">
                      Round {entry.round_number}
                    </span>
                  </div>

                  <div className="flex items-center gap-2">
                    {entry.is_valid ? (
                      <span className="flex items-center gap-1 text-[10px] text-agent-cost font-medium">
                        <CheckCircle2 className="w-3 h-3" />
                        Validated
                      </span>
                    ) : (
                      <span className="flex items-center gap-1 text-[10px] text-agent-security font-medium">
                        <AlertTriangle className="w-3 h-3" />
                        Retry
                      </span>
                    )}
                  </div>
                </div>

                {/* Formatted Content */}
                <StructuredEntryContent content={entry.content} />
              </div>
            );
          })
        )}
        <div ref={bottomRef} />
      </div>

      {/* Floating Jump to Bottom Button */}
      {!autoScroll && entries.length > 3 && (
        <button
          type="button"
          onClick={scrollToBottom}
          className="absolute bottom-6 right-8 flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-accent text-white text-xs font-semibold shadow-lg shadow-accent/40 hover:bg-accent/90 transition-all cursor-pointer"
        >
          <ArrowDown className="w-3.5 h-3.5" />
          Jump to latest
        </button>
      )}
    </div>
  );
}

/**
 * Parses and renders agent output (supporting JSON payloads or raw text)
 */
function StructuredEntryContent({ content }: { content: string }) {
  const parsed = useMemo(() => {
    if (!content) return null;
    try {
      const obj = JSON.parse(content);
      if (typeof obj === "object" && obj !== null) {
        return obj;
      }
    } catch {
      // not JSON
    }
    return null;
  }, [content]);

  // Clean content: strip emojis for a professional look
  const cleanContent = useMemo(() => stripEmojis(content), [content]);

  if (!parsed) {
    return (
      <div className="text-xs leading-relaxed font-sans font-normal prose-transcript">
        <ReactMarkdown components={markdownComponents}>
          {cleanContent}
        </ReactMarkdown>
      </div>
    );
  }

  // Structured Debater Output
  const proposed = parsed.proposed_architecture
    ? stripEmojis(String(parsed.proposed_architecture))
    : "";
  const tradeoff = parsed.primary_tradeoff
    ? stripEmojis(String(parsed.primary_tradeoff))
    : "";
  const args = Array.isArray(parsed.arguments) ? parsed.arguments : [];
  const critiques = Array.isArray(parsed.critique_of_opponents)
    ? parsed.critique_of_opponents
    : [];
  const concessions = Array.isArray(parsed.concessions)
    ? parsed.concessions
    : [];

  return (
    <div className="space-y-3 text-xs">
      {proposed && (
        <div className="p-2.5 rounded-lg bg-surface/80 border border-border/50">
          <span className="text-[11px] font-semibold text-muted uppercase tracking-wider block mb-1">
            Proposed Architecture
          </span>
          <div className="text-foreground leading-relaxed prose-transcript">
            <ReactMarkdown components={markdownComponents}>{proposed}</ReactMarkdown>
          </div>
        </div>
      )}

      {tradeoff && (
        <div className="p-2.5 rounded-lg bg-agent-judge-bg/40 border border-agent-judge/20">
          <span className="text-[11px] font-semibold text-agent-judge uppercase tracking-wider block mb-1">
            Primary Trade-Off
          </span>
          <div className="text-foreground/90 leading-relaxed prose-transcript">
            <ReactMarkdown components={markdownComponents}>{tradeoff}</ReactMarkdown>
          </div>
        </div>
      )}

      {args.length > 0 && (
        <div className="space-y-2">
          <span className="text-[11px] font-semibold text-muted uppercase tracking-wider block">
            Core Arguments ({args.length})
          </span>
          <div className="space-y-1.5">
            {args.map((arg: { claim?: string; evidence?: string; confidence?: string }, i: number) => (
              <div
                key={i}
                className="p-2.5 rounded-lg bg-black/40 border border-border/40 space-y-1"
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="font-medium text-foreground text-xs leading-snug flex-1 prose-transcript">
                    <ReactMarkdown components={markdownComponents}>{stripEmojis(String(arg.claim || ""))}</ReactMarkdown>
                  </div>
                  {arg.confidence && (
                    <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-border-subtle text-muted shrink-0">
                      conf: {arg.confidence}
                    </span>
                  )}
                </div>
                {arg.evidence && (
                  <div className="text-[11px] text-muted pl-3 border-l-2 border-border prose-transcript">
                    <span className="font-medium text-muted/80">Evidence:</span>{" "}
                    <ReactMarkdown components={markdownComponents}>{stripEmojis(String(arg.evidence))}</ReactMarkdown>
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {critiques.length > 0 && (
        <div className="space-y-1.5">
          <span className="text-[11px] font-semibold text-agent-security uppercase tracking-wider block">
            Critique of Opponents
          </span>
          {critiques.map((c: { target_agent?: string; target_claim_summary?: string; rebuttal?: string }, i: number) => (
            <div
              key={i}
              className="p-2 rounded-lg bg-agent-security-bg/30 border border-agent-security/20 text-[11px]"
            >
              <div className="font-semibold text-agent-security">
                Rebuttal to {c.target_agent || "Opponent"}:
              </div>
              {c.target_claim_summary && (
                <div className="text-muted line-through text-[10px] my-0.5">
                  &quot;{c.target_claim_summary}&quot;
                </div>
              )}
              <div className="text-foreground/90 mt-1 prose-transcript">
                <ReactMarkdown components={markdownComponents}>{stripEmojis(String(c.rebuttal || ""))}</ReactMarkdown>
              </div>
            </div>
          ))}
        </div>
      )}

      {concessions.length > 0 && (
        <div className="text-[11px] text-muted">
          <span className="font-semibold text-foreground">Concessions: </span>
          {concessions.map((c: string) => stripEmojis(c)).join(", ")}
        </div>
      )}
    </div>
  );
}
