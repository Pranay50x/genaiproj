/**
 * components/TradeOffMatrix.tsx
 *
 * Enterprise-grade visualization of the Judge's synthesis:
 *   - Recommended Architecture & Executive Summary
 *   - Pareto-Dominant Trade-Off Matrix table
 *   - Mandatory Mitigations & Action Plan
 *   - Consensus Points & Unresolved Tensions
 *   - Sacrificed Metrics
 */

"use client";

import { useState } from "react";
import {
  Gavel,
  ShieldCheck,
  CheckCircle2,
  Copy,
  Check,
  Award,
  Zap,
} from "lucide-react";
import type { JudgeOutput, Severity } from "@/types/debate";

interface TradeOffMatrixProps {
  matrix: JudgeOutput;
}

const SEVERITY_BADGES: Record<Severity, { label: string; className: string }> = {
  low: {
    label: "Low",
    className: "text-agent-cost bg-agent-cost-bg border-agent-cost/30",
  },
  medium: {
    label: "Medium",
    className: "text-agent-judge bg-agent-judge-bg border-agent-judge/30",
  },
  high: {
    label: "High",
    className: "text-orange-400 bg-orange-400/10 border-orange-400/30",
  },
  critical: {
    label: "Critical",
    className: "text-agent-security bg-agent-security-bg border-agent-security/30",
  },
};

export default function TradeOffMatrix({ matrix }: TradeOffMatrixProps) {
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    navigator.clipboard.writeText(JSON.stringify(matrix, null, 2));
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="glass-card p-6 md:p-8 space-y-8 animate-fade-in-up border-agent-judge/30">
      {/* Header Banner */}
      <div className="flex flex-wrap items-center justify-between gap-4 pb-6 border-b border-border/60">
        <div className="flex items-center gap-3">
          <div className="w-12 h-12 rounded-2xl bg-agent-judge-bg border border-agent-judge/40 flex items-center justify-center text-agent-judge shadow-lg shadow-agent-judge/10">
            <Gavel className="w-6 h-6" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-xl font-bold text-foreground">
                Pareto Synthesis & Trade-Off Matrix
              </h2>
              <span className="flex items-center gap-1 text-[11px] font-semibold px-2.5 py-0.5 rounded-full bg-agent-judge/15 text-agent-judge border border-agent-judge/30">
                <Award className="w-3.5 h-3.5" />
                Pareto Dominant
              </span>
            </div>
            <p className="text-xs text-muted mt-0.5">
              Synthesized by Google Gemini Judge across Cost, Security, and Scalability pillars
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={handleCopy}
          className="flex items-center gap-2 px-3.5 py-2 rounded-xl bg-surface-hover border border-border text-xs font-medium text-foreground hover:border-accent transition-all cursor-pointer"
        >
          {copied ? (
            <>
              <Check className="w-3.5 h-3.5 text-agent-cost" />
              Copied JSON
            </>
          ) : (
            <>
              <Copy className="w-3.5 h-3.5 text-muted" />
              Export JSON
            </>
          )}
        </button>
      </div>

      {/* Recommended Architecture Card */}
      <div className="p-6 rounded-2xl bg-gradient-to-br from-agent-judge-bg/50 via-black/40 to-black/60 border border-agent-judge/30 space-y-3">
        <span className="flex items-center gap-2 text-xs font-semibold text-agent-judge uppercase tracking-wider">
          <ShieldCheck className="w-4 h-4" />
          Recommended Architecture
        </span>
        <p className="text-base font-medium text-foreground leading-relaxed">
          {matrix.recommended_architecture}
        </p>
        {matrix.debate_summary && (
          <p className="text-xs text-muted leading-relaxed pt-2 border-t border-border/40">
            {matrix.debate_summary}
          </p>
        )}
      </div>

      {/* Trade-Off Matrix Table */}
      {matrix.trade_off_matrix && matrix.trade_off_matrix.length > 0 && (
        <div className="space-y-3">
          <h3 className="text-sm font-semibold text-foreground flex items-center gap-2">
            <Zap className="w-4 h-4 text-accent" />
            Decision Impact Matrix
          </h3>
          <div className="overflow-x-auto rounded-xl border border-border bg-black/30">
            <table className="w-full text-left text-xs">
              <thead className="bg-surface/90 text-muted uppercase font-mono text-[10px] tracking-wider border-b border-border">
                <tr>
                  <th className="py-3 px-4">Architectural Decision</th>
                  <th className="py-3 px-4">Cost Impact</th>
                  <th className="py-3 px-4">Security Impact</th>
                  <th className="py-3 px-4">Scalability Impact</th>
                  <th className="py-3 px-4 text-center">Risk</th>
                  <th className="py-3 px-4 text-center">Pareto</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border/40">
                {matrix.trade_off_matrix.map((row, idx) => {
                  const severityConfig =
                    SEVERITY_BADGES[row.risk_severity] || SEVERITY_BADGES.medium;
                  return (
                    <tr
                      key={idx}
                      className="hover:bg-white/[0.02] transition-colors"
                    >
                      <td className="py-3.5 px-4 font-medium text-foreground max-w-xs">
                        {row.decision}
                      </td>
                      <td className="py-3.5 px-4 text-agent-cost/90">
                        {row.cost_impact}
                      </td>
                      <td className="py-3.5 px-4 text-agent-security/90">
                        {row.security_impact}
                      </td>
                      <td className="py-3.5 px-4 text-agent-scalability/90">
                        {row.scalability_impact}
                      </td>
                      <td className="py-3.5 px-4 text-center">
                        <span
                          className={`inline-block px-2.5 py-0.5 rounded-full text-[10px] font-semibold border ${severityConfig.className}`}
                        >
                          {severityConfig.label}
                        </span>
                      </td>
                      <td className="py-3.5 px-4 text-center">
                        {row.pareto_dominant ? (
                          <span className="inline-flex items-center gap-1 text-[10px] text-agent-cost font-semibold">
                            <CheckCircle2 className="w-3.5 h-3.5 inline" />
                            Yes
                          </span>
                        ) : (
                          <span className="text-[10px] text-muted">No</span>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Mandatory Mitigations */}
      {matrix.mandatory_mitigations && matrix.mandatory_mitigations.length > 0 && (
        <div className="space-y-3">
          <h3 className="text-sm font-semibold text-foreground flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-agent-security" />
            Mandatory Engineering Mitigations
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {matrix.mandatory_mitigations.map((item, idx) => {
              const severityConfig =
                SEVERITY_BADGES[item.priority] || SEVERITY_BADGES.medium;
              return (
                <div
                  key={idx}
                  className="p-4 rounded-xl border border-border bg-black/30 flex flex-col justify-between gap-3"
                >
                  <div className="space-y-1.5">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-[10px] font-mono text-muted uppercase">
                        Ref: {item.decision_ref}
                      </span>
                      <span
                        className={`px-2 py-0.5 rounded text-[10px] font-semibold border ${severityConfig.className}`}
                      >
                        {severityConfig.label}
                      </span>
                    </div>
                    <p className="text-xs font-medium text-foreground leading-relaxed">
                      {item.action}
                    </p>
                  </div>
                  {item.owner_suggestion && (
                    <div className="text-[11px] text-muted pt-2 border-t border-border/30">
                      Suggested Owner:{" "}
                      <span className="text-foreground font-medium">
                        {item.owner_suggestion}
                      </span>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Consensus Points vs Unresolved Tensions */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Consensus */}
        <div className="p-5 rounded-xl border border-agent-cost/30 bg-agent-cost-bg/20 space-y-3">
          <span className="flex items-center gap-1.5 text-xs font-semibold text-agent-cost uppercase tracking-wider">
            <CheckCircle2 className="w-3.5 h-3.5" />
            Consensus Points
          </span>
          <ul className="space-y-2 text-xs text-foreground/90 leading-relaxed">
            {matrix.consensus_points && matrix.consensus_points.length > 0 ? (
              matrix.consensus_points.map((pt, i) => (
                <li key={i} className="flex items-start gap-2">
                  <span className="text-agent-cost mt-0.5">•</span>
                  <span>{pt}</span>
                </li>
              ))
            ) : (
              <li className="text-muted italic">No strict consensus reached.</li>
            )}
          </ul>
        </div>

        {/* Unresolved Tensions */}
        <div className="p-5 rounded-xl border border-orange-400/30 bg-orange-400/10 space-y-3">
          <span className="flex items-center gap-1.5 text-xs font-semibold text-orange-400 uppercase tracking-wider">
            <Award className="w-3.5 h-3.5" />
            Unresolved Tensions
          </span>
          <ul className="space-y-2 text-xs text-foreground/90 leading-relaxed">
            {matrix.unresolved_tensions && matrix.unresolved_tensions.length > 0 ? (
              matrix.unresolved_tensions.map((pt, i) => (
                <li key={i} className="flex items-start gap-2">
                  <span className="text-orange-400 mt-0.5">•</span>
                  <span>{pt}</span>
                </li>
              ))
            ) : (
              <li className="text-muted italic">None recorded.</li>
            )}
          </ul>
        </div>
      </div>

      {/* Sacrificed Metrics Chips */}
      {matrix.sacrificed_metrics && matrix.sacrificed_metrics.length > 0 && (
        <div className="space-y-2">
          <span className="text-xs font-semibold text-muted uppercase tracking-wider block">
            Explicitly Sacrificed Metrics
          </span>
          <div className="flex flex-wrap gap-2">
            {matrix.sacrificed_metrics.map((metric, i) => (
              <span
                key={i}
                className="px-3 py-1 rounded-lg text-xs font-mono font-medium bg-agent-security-bg text-agent-security border border-agent-security/30"
              >
                ✕ {metric}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
