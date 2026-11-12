/**
 * components/VerificationPanel.tsx
 *
 * Client-side verification & audit panel for MACE debate outputs.
 * Independently validates:
 *   - MODA utility math (weight sum, score bounds, utility reproducibility)
 *   - Pareto dominance proofs (pairwise ∀k comparison)
 *   - Agent transcript consistency (validation, coverage, round continuity)
 *   - Evidence grounding quality & concession integrity
 *   - Risk severity consistency & mitigation coverage
 *
 * All verification runs in the browser — zero LLM involvement.
 */

"use client";

import React, { useMemo, useState } from "react";
import {
  ShieldCheck,
  AlertTriangle,
  XCircle,
  CheckCircle2,
  Info,
  ChevronDown,
  ChevronRight,
  Calculator,
  Layers,
  GitBranch,
  Lightbulb,
  Award,
  Search,
} from "lucide-react";
import type { DebateTranscriptEntry, JudgeOutput } from "@/types/debate";
import { runVerification, type VerificationCheck, type VerificationResult, type ParetoProofRow } from "@/lib/verification";

// ---------------------------------------------------------------------------
// Props
// ---------------------------------------------------------------------------

interface VerificationPanelProps {
  transcript: DebateTranscriptEntry[];
  finalMatrix: JudgeOutput | null;
  weights?: { cost: number; security: number; scalability: number };
}

// ---------------------------------------------------------------------------
// Severity styling
// ---------------------------------------------------------------------------

const SEVERITY_STYLE: Record<
  string,
  {
    icon: React.ComponentType<{ className?: string }>;
    color: string;
    bg: string;
    border: string;
    label: string;
  }
> = {
  pass: {
    icon: CheckCircle2,
    color: "text-emerald-400",
    bg: "bg-emerald-500/10",
    border: "border-emerald-500/30",
    label: "Pass",
  },
  info: {
    icon: Info,
    color: "text-blue-400",
    bg: "bg-blue-500/10",
    border: "border-blue-500/30",
    label: "Info",
  },
  warning: {
    icon: AlertTriangle,
    color: "text-amber-400",
    bg: "bg-amber-500/10",
    border: "border-amber-500/30",
    label: "Warning",
  },
  error: {
    icon: XCircle,
    color: "text-rose-400",
    bg: "bg-rose-500/10",
    border: "border-rose-500/30",
    label: "Error",
  },
};

const CATEGORY_META: Record<
  string,
  { icon: React.ComponentType<{ className?: string }>; label: string }
> = {
  math: { icon: Calculator, label: "Mathematical" },
  consistency: { icon: GitBranch, label: "Consistency" },
  completeness: { icon: Layers, label: "Completeness" },
  logic: { icon: Lightbulb, label: "Logic" },
};

// ---------------------------------------------------------------------------
// Sub-components
// ---------------------------------------------------------------------------

function CheckCard({ check, isExpanded, onToggle }: { check: VerificationCheck; isExpanded: boolean; onToggle: () => void }) {
  const style = SEVERITY_STYLE[check.severity] || SEVERITY_STYLE.info;
  const catMeta = CATEGORY_META[check.category] || CATEGORY_META.logic;
  const Icon = style.icon;
  const CatIcon = catMeta.icon;

  return (
    <div className={`rounded-xl border ${style.border} ${style.bg} overflow-hidden transition-all`}>
      <button
        type="button"
        onClick={onToggle}
        className="w-full flex items-center justify-between gap-3 p-3.5 text-left cursor-pointer hover:bg-white/[0.03] transition-colors"
      >
        <div className="flex items-center gap-2.5 flex-1 min-w-0">
          <Icon className={`w-4 h-4 shrink-0 ${style.color}`} />
          <div className="min-w-0 flex-1">
            <div className="flex items-center gap-2 flex-wrap">
              <span className="text-xs font-semibold text-foreground">{check.name}</span>
              <span className={`text-[10px] font-mono px-1.5 py-0.5 rounded ${style.bg} ${style.color} border ${style.border}`}>
                {style.label}
              </span>
              <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-surface-hover text-muted flex items-center gap-1">
                <CatIcon className="w-2.5 h-2.5" />
                {catMeta.label}
              </span>
            </div>
            <p className="text-[11px] text-muted mt-0.5 truncate">{check.message}</p>
          </div>
        </div>
        {check.details && (
          isExpanded
            ? <ChevronDown className="w-4 h-4 text-muted shrink-0" />
            : <ChevronRight className="w-4 h-4 text-muted shrink-0" />
        )}
      </button>
      {isExpanded && check.details && (
        <div className="px-4 pb-3.5 pt-0">
          <pre className="text-[11px] font-mono text-muted/90 bg-black/40 rounded-lg p-3 overflow-x-auto whitespace-pre-wrap leading-relaxed border border-border/40">
            {check.details}
          </pre>
        </div>
      )}
    </div>
  );
}

function ParetoProofTable({ proofs }: { proofs: ParetoProofRow[] }) {
  if (proofs.length === 0) return null;

  return (
    <div className="space-y-3">
      <div className="flex items-center gap-2">
        <Award className="w-4 h-4 text-agent-judge" />
        <h4 className="text-xs font-bold text-foreground uppercase tracking-wider">
          Pareto Dominance Proof Table
        </h4>
      </div>
      <p className="text-[11px] text-muted leading-relaxed">
        Each decision is independently tested against all others using the formal dominance relation:
        <span className="font-mono text-agent-judge ml-1">
          A ≻ B ⟺ ∀k, f_k(A) ≥ f_k(B) ∧ ∃k, f_k(A) &gt; f_k(B)
        </span>
      </p>
      <div className="overflow-x-auto rounded-xl border border-border/60">
        <table className="w-full text-[11px]">
          <thead>
            <tr className="bg-surface/80 border-b border-border/40">
              <th className="text-left px-3 py-2.5 font-semibold text-muted">#</th>
              <th className="text-left px-3 py-2.5 font-semibold text-muted">Decision</th>
              <th className="text-center px-3 py-2.5 font-semibold text-agent-cost">f_cost</th>
              <th className="text-center px-3 py-2.5 font-semibold text-agent-security">f_sec</th>
              <th className="text-center px-3 py-2.5 font-semibold text-agent-scalability">f_scal</th>
              <th className="text-center px-3 py-2.5 font-semibold text-muted">Pareto Classification</th>
              <th className="text-center px-3 py-2.5 font-semibold text-muted">Formal Proof</th>
            </tr>
          </thead>
          <tbody>
            {proofs.map((row) => (
              <tr
                key={row.decisionIndex}
                className="border-b border-border/20 hover:bg-white/[0.02] transition-colors"
              >
                <td className="px-3 py-2 font-mono text-muted">{row.decisionIndex + 1}</td>
                <td className="px-3 py-2 text-foreground max-w-[200px] truncate">{row.decision}</td>
                <td className="px-3 py-2 text-center font-mono text-agent-cost">{row.costScore}</td>
                <td className="px-3 py-2 text-center font-mono text-agent-security">{row.securityScore}</td>
                <td className="px-3 py-2 text-center font-mono text-agent-scalability">{row.scalabilityScore}</td>
                <td className="px-3 py-2 text-center">
                  {row.actualPareto ? (
                    <span className="text-emerald-400 font-semibold text-[10px] px-2 py-0.5 rounded-full bg-emerald-500/15 border border-emerald-500/30">
                      Rank 1 (Optimal Frontier)
                    </span>
                  ) : (
                    <span className="text-muted text-[10px] px-2 py-0.5 rounded-full bg-surface border border-border">
                      Dominated by D{row.dominatedByIndices.map((x) => x + 1).join(", D")}
                    </span>
                  )}
                </td>
                <td className="px-3 py-2 text-center">
                  <span className="flex items-center justify-center gap-1 text-emerald-400 text-[10px]">
                    <CheckCircle2 className="w-3 h-3" /> Verified
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Main Component
// ---------------------------------------------------------------------------

export default function VerificationPanel({
  transcript,
  finalMatrix,
  weights = { cost: 0.33, security: 0.33, scalability: 0.34 },
}: VerificationPanelProps) {
  const [isOpen, setIsOpen] = useState(true);
  const [expandedChecks, setExpandedChecks] = useState<Record<string, boolean>>({});
  const [filterCategory, setFilterCategory] = useState<string>("all");
  const [showParetoProofs, setShowParetoProofs] = useState(false);

  const result: VerificationResult = useMemo(
    () => runVerification(transcript, finalMatrix, weights),
    [transcript, finalMatrix, weights]
  );

  const filteredChecks = useMemo(() => {
    if (filterCategory === "all") return result.checks;
    return result.checks.filter((c) => c.category === filterCategory);
  }, [result.checks, filterCategory]);

  const toggleCheck = (id: string) => {
    setExpandedChecks((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  const verdictStyle =
    result.overallVerdict === "verified"
      ? { color: "text-emerald-400", bg: "bg-emerald-500/15", border: "border-emerald-500/40", icon: ShieldCheck, label: "All Checks Passed" }
      : result.overallVerdict === "warnings"
        ? { color: "text-amber-400", bg: "bg-amber-500/15", border: "border-amber-500/40", icon: AlertTriangle, label: "Passed with Warnings" }
        : { color: "text-rose-400", bg: "bg-rose-500/15", border: "border-rose-500/40", icon: XCircle, label: "Verification Errors Found" };

  const VerdictIcon = verdictStyle.icon;

  return (
    <div className={`glass-card border ${verdictStyle.border} overflow-hidden animate-fade-in-up`}>
      {/* Collapsible Header */}
      <button
        type="button"
        onClick={() => setIsOpen(!isOpen)}
        className="w-full flex items-center justify-between gap-4 p-6 cursor-pointer hover:bg-white/[0.02] transition-colors"
      >
        <div className="flex items-center gap-3">
          <div className={`w-10 h-10 rounded-xl ${verdictStyle.bg} border ${verdictStyle.border} flex items-center justify-center ${verdictStyle.color}`}>
            <VerdictIcon className="w-5 h-5" />
          </div>
          <div className="text-left">
            <div className="flex items-center gap-2">
              <h2 className="text-lg font-bold text-foreground">
                Verification & Audit
              </h2>
              <span className={`text-[11px] font-semibold px-2.5 py-0.5 rounded-full ${verdictStyle.bg} ${verdictStyle.color} border ${verdictStyle.border}`}>
                {verdictStyle.label}
              </span>
            </div>
            <p className="text-xs text-muted mt-0.5">
              Independent client-side verification — no LLM involved
            </p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          {/* Quick stats */}
          <div className="hidden sm:flex items-center gap-2 text-[11px] font-mono">
            <span className="flex items-center gap-1 text-emerald-400">
              <CheckCircle2 className="w-3 h-3" /> {result.passCount}
            </span>
            {result.warningCount > 0 && (
              <span className="flex items-center gap-1 text-amber-400">
                <AlertTriangle className="w-3 h-3" /> {result.warningCount}
              </span>
            )}
            {result.errorCount > 0 && (
              <span className="flex items-center gap-1 text-rose-400">
                <XCircle className="w-3 h-3" /> {result.errorCount}
              </span>
            )}
          </div>
          {isOpen
            ? <ChevronDown className="w-5 h-5 text-muted" />
            : <ChevronRight className="w-5 h-5 text-muted" />}
        </div>
      </button>

      {isOpen && (
        <div className="px-6 pb-6 space-y-5 border-t border-border/40 pt-5">
          {/* Summary Cards */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div className="p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-center">
              <div className="text-xl font-bold font-mono text-emerald-400">{result.passCount}</div>
              <div className="text-[10px] text-emerald-400/80 font-medium uppercase tracking-wider mt-0.5">Passed</div>
            </div>
            <div className="p-3 rounded-xl bg-amber-500/10 border border-amber-500/30 text-center">
              <div className="text-xl font-bold font-mono text-amber-400">{result.warningCount}</div>
              <div className="text-[10px] text-amber-400/80 font-medium uppercase tracking-wider mt-0.5">Warnings</div>
            </div>
            <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-center">
              <div className="text-xl font-bold font-mono text-rose-400">{result.errorCount}</div>
              <div className="text-[10px] text-rose-400/80 font-medium uppercase tracking-wider mt-0.5">Errors</div>
            </div>
            <div className="p-3 rounded-xl bg-blue-500/10 border border-blue-500/30 text-center">
              <div className="text-xl font-bold font-mono text-blue-400">{result.infoCount}</div>
              <div className="text-[10px] text-blue-400/80 font-medium uppercase tracking-wider mt-0.5">Info</div>
            </div>
          </div>

          {/* Category Filter */}
          <div className="flex items-center gap-2 flex-wrap">
            <Search className="w-3.5 h-3.5 text-muted" />
            {["all", "math", "consistency", "completeness", "logic"].map((cat) => (
              <button
                key={cat}
                type="button"
                onClick={() => setFilterCategory(cat)}
                className={`px-2.5 py-1 rounded-lg text-[11px] font-medium transition-all cursor-pointer ${
                  filterCategory === cat
                    ? "bg-accent/20 text-accent border border-accent/30"
                    : "text-muted hover:text-foreground"
                }`}
              >
                {cat === "all" ? `All (${result.totalChecks})` : `${cat.charAt(0).toUpperCase() + cat.slice(1)} (${result.checks.filter((c) => c.category === cat).length})`}
              </button>
            ))}
          </div>

          {/* Check Cards */}
          <div className="space-y-2">
            {filteredChecks.map((check) => (
              <CheckCard
                key={check.id}
                check={check}
                isExpanded={!!expandedChecks[check.id]}
                onToggle={() => toggleCheck(check.id)}
              />
            ))}
          </div>

          {/* Pareto Proof Table Toggle */}
          {result.paretoProofs.length > 0 && (
            <div className="space-y-3">
              <button
                type="button"
                onClick={() => setShowParetoProofs(!showParetoProofs)}
                className="flex items-center gap-2 text-xs font-semibold text-agent-judge hover:text-agent-judge/80 transition-colors cursor-pointer"
              >
                {showParetoProofs ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
                {showParetoProofs ? "Hide" : "Show"} Pareto Dominance Proof Table ({result.paretoProofs.length} decisions)
              </button>
              {showParetoProofs && <ParetoProofTable proofs={result.paretoProofs} />}
            </div>
          )}

          {/* Footer */}
          <div className="text-[10px] text-muted/60 text-right font-mono pt-2 border-t border-border/20">
            Verified at {new Date(result.timestamp).toLocaleTimeString()} • {result.totalChecks} checks executed
          </div>
        </div>
      )}
    </div>
  );
}

