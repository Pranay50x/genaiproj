/**
 * components/TradeOffMatrix.tsx
 *
 * Enterprise-grade visualization of the Judge's Pareto Synthesis:
 *   - Executive KPI Summary (Decisions, Pareto Ratio, Risk Distribution)
 *   - Interactive Multi-Dimensional Filter & Search Toolbar
 *   - High-Contrast Decision Impact Table with distinct Cost & Risk Highlights
 *   - Interactive Mandatory Mitigations Action Plan (with interactive status tracking)
 *   - Consensus Points & Unresolved Tensions breakdown
 *   - Explicitly Sacrificed Metrics chips
 *   - Multi-format Export: JSON, Markdown ADR, and File Download
 */

"use client";

import { useState, useMemo } from "react";
import {
  Gavel,
  ShieldCheck,
  CheckCircle2,
  Copy,
  Check,
  Award,
  Zap,
  DollarSign,
  Shield,
  Activity,
  AlertTriangle,
  Download,
  Search,
  FileText,
  Clock,
  UserCheck,
} from "lucide-react";
import type { JudgeOutput, Severity } from "@/types/debate";

interface TradeOffMatrixProps {
  matrix: JudgeOutput;
}

const SEVERITY_CONFIG: Record<
  Severity,
  {
    label: string;
    badgeClass: string;
    borderClass: string;
    bgClass: string;
    textClass: string;
  }
> = {
  low: {
    label: "Low Risk",
    badgeClass: "text-emerald-400 bg-emerald-500/10 border-emerald-500/30 whitespace-nowrap shrink-0",
    borderClass: "border-emerald-500/40",
    bgClass: "bg-emerald-500/10",
    textClass: "text-emerald-400",
  },
  medium: {
    label: "Medium Risk",
    badgeClass: "text-amber-300 bg-amber-400/10 border-amber-400/30 whitespace-nowrap shrink-0",
    borderClass: "border-amber-400/40",
    bgClass: "bg-amber-400/10",
    textClass: "text-amber-300",
  },
  high: {
    label: "High Risk",
    badgeClass: "text-orange-400 bg-orange-400/10 border-orange-400/30 whitespace-nowrap shrink-0",
    borderClass: "border-orange-400/40",
    bgClass: "bg-orange-400/10",
    textClass: "text-orange-400",
  },
  critical: {
    label: "Critical Risk",
    badgeClass: "text-rose-400 bg-rose-500/15 border-rose-500/40 animate-pulse whitespace-nowrap shrink-0",
    borderClass: "border-rose-500/50",
    bgClass: "bg-rose-500/20",
    textClass: "text-rose-400",
  },
};

type MitigationStatus = "pending" | "in_progress" | "resolved";

export default function TradeOffMatrix({ matrix }: TradeOffMatrixProps) {
  // Action & Export state
  const [copiedJson, setCopiedJson] = useState(false);
  const [copiedAdr, setCopiedAdr] = useState(false);

  // Search & Filter state
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedSeverity, setSelectedSeverity] = useState<Severity | "all">("all");
  const [paretoOnly, setParetoOnly] = useState(false);

  // Interactive mitigation completion state
  const [mitigationStatuses, setMitigationStatuses] = useState<Record<number, MitigationStatus>>({});

  const toggleMitigationStatus = (index: number) => {
    setMitigationStatuses((prev) => {
      const current = prev[index] || "pending";
      const next: MitigationStatus =
        current === "pending"
          ? "in_progress"
          : current === "in_progress"
          ? "resolved"
          : "pending";
      return { ...prev, [index]: next };
    });
  };

  // KPI Calculations
  const totalDecisions = matrix.trade_off_matrix?.length || 0;
  const paretoDominantCount =
    matrix.trade_off_matrix?.filter((r) => r.pareto_dominant).length || 0;
  const paretoRatio = totalDecisions > 0 ? Math.round((paretoDominantCount / totalDecisions) * 100) : 0;

  const severityCounts = useMemo(() => {
    const counts = { critical: 0, high: 0, medium: 0, low: 0 };
    matrix.trade_off_matrix?.forEach((r) => {
      if (counts[r.risk_severity] !== undefined) {
        counts[r.risk_severity]++;
      }
    });
    return counts;
  }, [matrix]);

  // Filtered Decision Matrix Rows
  const filteredRows = useMemo(() => {
    if (!matrix.trade_off_matrix) return [];
    return matrix.trade_off_matrix.filter((row) => {
      // Severity filter
      if (selectedSeverity !== "all" && row.risk_severity !== selectedSeverity) {
        return false;
      }
      // Pareto filter
      if (paretoOnly && !row.pareto_dominant) {
        return false;
      }
      // Search query filter
      if (searchQuery.trim()) {
        const q = searchQuery.toLowerCase();
        const matchesDecision = row.decision.toLowerCase().includes(q);
        const matchesCost = row.cost_impact.toLowerCase().includes(q);
        const matchesSecurity = row.security_impact.toLowerCase().includes(q);
        const matchesScalability = row.scalability_impact.toLowerCase().includes(q);
        return matchesDecision || matchesCost || matchesSecurity || matchesScalability;
      }
      return true;
    });
  }, [matrix, selectedSeverity, paretoOnly, searchQuery]);

  // Export handlers
  const handleCopyJson = () => {
    navigator.clipboard.writeText(JSON.stringify(matrix, null, 2));
    setCopiedJson(true);
    setTimeout(() => setCopiedJson(false), 2000);
  };

  const generateMarkdownReport = (): string => {
    let md = `# Architecture Decision Record & Trade-Off Matrix\n\n`;
    md += `**Synthesizer:** MACE Judge (Google Gemini Pareto Synthesis)\n`;
    md += `**Date:** ${new Date().toISOString().split("T")[0]}\n\n`;
    md += `## 1. Recommended Architecture\n\n${matrix.recommended_architecture}\n\n`;

    if (matrix.debate_summary) {
      md += `> **Executive Synthesis:** ${matrix.debate_summary}\n\n`;
    }

    md += `## 2. Trade-Off Impact Matrix\n\n`;
    md += `| Architectural Decision | Cost Impact | Security Impact | Scalability Impact | Risk Severity | Pareto Optimal |\n`;
    md += `|---|---|---|---|---|---|\n`;
    matrix.trade_off_matrix?.forEach((row) => {
      md += `| ${row.decision.replace(/\|/g, "\\|")} | ${row.cost_impact.replace(/\|/g, "\\|")} | ${row.security_impact.replace(/\|/g, "\\|")} | ${row.scalability_impact.replace(/\|/g, "\\|")} | **${row.risk_severity.toUpperCase()}** | ${row.pareto_dominant ? "Yes" : "No"} |\n`;
    });

    if (matrix.mandatory_mitigations?.length) {
      md += `\n## 3. Mandatory Engineering Mitigations\n\n`;
      matrix.mandatory_mitigations.forEach((m, idx) => {
        md += `${idx + 1}. **[${m.priority.toUpperCase()}]** Ref: \`${m.decision_ref}\` — ${m.action} *(Suggested Owner: ${m.owner_suggestion || "Unassigned"})*\n`;
      });
    }

    if (matrix.consensus_points?.length) {
      md += `\n## 4. Consensus Points\n\n`;
      matrix.consensus_points.forEach((pt) => {
        md += `- ${pt}\n`;
      });
    }

    if (matrix.unresolved_tensions?.length) {
      md += `\n## 5. Unresolved Tensions & Trade-Offs\n\n`;
      matrix.unresolved_tensions.forEach((t) => {
        md += `- ⚠️ ${t}\n`;
      });
    }

    if (matrix.sacrificed_metrics?.length) {
      md += `\n## 6. Explicitly Sacrificed Metrics\n\n`;
      matrix.sacrificed_metrics.forEach((s) => {
        md += `- ✕ \`${s}\`\n`;
      });
    }

    return md;
  };

  const handleCopyAdr = () => {
    const report = generateMarkdownReport();
    navigator.clipboard.writeText(report);
    setCopiedAdr(true);
    setTimeout(() => setCopiedAdr(false), 2000);
  };

  const handleDownloadReport = () => {
    const report = generateMarkdownReport();
    const blob = new Blob([report], { type: "text/markdown;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `mace-tradeoff-matrix-${Date.now()}.md`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };

  // Mitigations Progress
  const resolvedMitigationsCount = Object.values(mitigationStatuses).filter(
    (s) => s === "resolved"
  ).length;
  const totalMitigations = matrix.mandatory_mitigations?.length || 0;
  const mitigationProgressPercent =
    totalMitigations > 0
      ? Math.round((resolvedMitigationsCount / totalMitigations) * 100)
      : 0;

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
                Pareto Optimal
              </span>
            </div>
            <p className="text-xs text-muted mt-0.5">
              Autonomous Pareto synthesis generated by Judge node across Cost, Security, and Scalability
            </p>
          </div>
        </div>

        {/* Action Buttons: Export JSON, Export Markdown ADR, Download Report */}
        <div className="flex items-center gap-2 flex-wrap">
          <button
            type="button"
            onClick={handleCopyJson}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-surface-hover border border-border text-xs font-medium text-foreground hover:border-accent hover:text-accent transition-all cursor-pointer"
          >
            {copiedJson ? (
              <>
                <Check className="w-3.5 h-3.5 text-agent-cost" />
                Copied JSON
              </>
            ) : (
              <>
                <Copy className="w-3.5 h-3.5 text-muted" />
                JSON
              </>
            )}
          </button>

          <button
            type="button"
            onClick={handleCopyAdr}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-surface-hover border border-border text-xs font-medium text-foreground hover:border-accent hover:text-accent transition-all cursor-pointer"
          >
            {copiedAdr ? (
              <>
                <Check className="w-3.5 h-3.5 text-agent-cost" />
                Copied Markdown
              </>
            ) : (
              <>
                <FileText className="w-3.5 h-3.5 text-muted" />
                Copy ADR
              </>
            )}
          </button>

          <button
            type="button"
            onClick={handleDownloadReport}
            className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-accent text-white text-xs font-semibold hover:bg-accent/90 shadow-md shadow-accent/20 transition-all cursor-pointer"
          >
            <Download className="w-3.5 h-3.5" />
            Download Report
          </button>
        </div>
      </div>

      {/* KPI Summary Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        {/* Total Decisions */}
        <div className="p-4 rounded-xl bg-surface/90 border border-border/80 flex flex-col justify-between">
          <span className="text-[11px] font-medium text-muted uppercase tracking-wider">
            Evaluated Decisions
          </span>
          <div className="flex items-baseline gap-2 mt-2">
            <span className="text-2xl font-bold font-mono text-foreground">
              {totalDecisions}
            </span>
            <span className="text-xs text-muted">points</span>
          </div>
        </div>

        {/* Pareto Dominance */}
        <div className="p-4 rounded-xl bg-surface/90 border border-agent-judge/30 flex flex-col justify-between">
          <span className="text-[11px] font-medium text-agent-judge uppercase tracking-wider flex items-center gap-1">
            <Award className="w-3 h-3" />
            Pareto Frontier
          </span>
          <div className="flex items-baseline gap-2 mt-2">
            <span className="text-2xl font-bold font-mono text-agent-judge">
              {paretoRatio}%
            </span>
            <span className="text-xs text-muted font-mono">
              ({paretoDominantCount}/{totalDecisions})
            </span>
          </div>
        </div>

        {/* Risk Profile */}
        <div className="p-4 rounded-xl bg-surface/90 border border-border/80 flex flex-col justify-between">
          <span className="text-[11px] font-medium text-muted uppercase tracking-wider">
            Risk Distribution
          </span>
          <div className="flex items-center gap-1.5 mt-2 flex-wrap">
            {severityCounts.critical > 0 && (
              <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-agent-security-bg text-agent-security border border-agent-security/40">
                {severityCounts.critical} Crit
              </span>
            )}
            {severityCounts.high > 0 && (
              <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-orange-400/10 text-orange-400 border border-orange-400/40">
                {severityCounts.high} High
              </span>
            )}
            <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-surface-hover text-muted border border-border">
              {severityCounts.medium + severityCounts.low} Med/Low
            </span>
          </div>
        </div>

        {/* Mitigations Tracker */}
        <div className="p-4 rounded-xl bg-surface/90 border border-border/80 flex flex-col justify-between">
          <span className="text-[11px] font-medium text-muted uppercase tracking-wider">
            Mitigation Actions
          </span>
          <div className="flex items-baseline gap-2 mt-2">
            <span className="text-2xl font-bold font-mono text-agent-cost">
              {resolvedMitigationsCount}/{totalMitigations}
            </span>
            <span className="text-xs text-muted">completed</span>
          </div>
        </div>
      </div>

      {/* Recommended Architecture Card */}
      <div className="p-6 rounded-2xl bg-gradient-to-br from-agent-judge-bg/40 via-surface/60 to-black/80 border border-agent-judge/35 space-y-3 shadow-xl">
        <div className="flex items-center justify-between">
          <span className="flex items-center gap-2 text-xs font-semibold text-agent-judge uppercase tracking-wider">
            <ShieldCheck className="w-4 h-4" />
            Synthesized Architecture Recommendation
          </span>
          <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-agent-judge/10 text-agent-judge border border-agent-judge/20">
            Non-Dominated Equilibrium
          </span>
        </div>
        <p className="text-base font-medium text-foreground leading-relaxed">
          {matrix.recommended_architecture}
        </p>
        {matrix.debate_summary && (
          <p className="text-xs text-muted leading-relaxed pt-3 border-t border-border/40">
            {matrix.debate_summary}
          </p>
        )}
      </div>

      {/* Decision Impact Matrix Section */}
      {matrix.trade_off_matrix && matrix.trade_off_matrix.length > 0 && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h3 className="text-sm font-semibold text-foreground flex items-center gap-2">
              <Zap className="w-4 h-4 text-accent" />
              Decision Impact & Risk Matrix
            </h3>

            {/* Table Filters Toolbar */}
            <div className="flex items-center gap-2 flex-wrap text-xs">
              {/* Search input */}
              <div className="relative">
                <Search className="w-3.5 h-3.5 text-muted absolute left-2.5 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  placeholder="Filter decisions or impacts..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="pl-8 pr-3 py-1 rounded-lg bg-black/40 border border-border text-xs text-foreground placeholder:text-muted/60 focus:outline-none focus:border-accent w-48"
                />
              </div>

              {/* Severity Pills */}
              <div className="flex items-center rounded-lg bg-black/40 p-0.5 border border-border">
                <button
                  type="button"
                  onClick={() => setSelectedSeverity("all")}
                  className={`px-2 py-0.5 rounded text-[11px] font-medium transition-colors cursor-pointer ${
                    selectedSeverity === "all"
                      ? "bg-accent/20 text-accent font-semibold"
                      : "text-muted hover:text-foreground"
                  }`}
                >
                  All ({totalDecisions})
                </button>
                <button
                  type="button"
                  onClick={() => setSelectedSeverity("critical")}
                  className={`px-2 py-0.5 rounded text-[11px] font-medium transition-colors cursor-pointer ${
                    selectedSeverity === "critical"
                      ? "bg-agent-security-bg text-agent-security font-semibold"
                      : "text-muted hover:text-foreground"
                  }`}
                >
                  Crit ({severityCounts.critical})
                </button>
                <button
                  type="button"
                  onClick={() => setSelectedSeverity("high")}
                  className={`px-2 py-0.5 rounded text-[11px] font-medium transition-colors cursor-pointer ${
                    selectedSeverity === "high"
                      ? "bg-orange-400/20 text-orange-400 font-semibold"
                      : "text-muted hover:text-foreground"
                  }`}
                >
                  High ({severityCounts.high})
                </button>
              </div>

              {/* Pareto Only Toggle */}
              <button
                type="button"
                onClick={() => setParetoOnly(!paretoOnly)}
                className={`flex items-center gap-1 px-2.5 py-1 rounded-lg border text-[11px] font-medium transition-colors cursor-pointer ${
                  paretoOnly
                    ? "bg-agent-judge/20 text-agent-judge border-agent-judge/40"
                    : "bg-black/30 border-border text-muted hover:text-foreground"
                }`}
              >
                <Award className="w-3 h-3" />
                Pareto Only
              </button>
            </div>
          </div>

          {/* Table Container */}
          <div className="overflow-x-auto rounded-xl border border-border bg-black/30">
            <table className="w-full text-left text-xs">
              <thead className="bg-surface/90 text-muted uppercase font-mono text-[10px] tracking-wider border-b border-border">
                <tr>
                  <th className="py-3 px-4 w-[24%]">Architectural Decision</th>
                  <th className="py-3 px-4 w-[20%]">
                    <span className="flex items-center gap-1.5 text-agent-cost font-semibold">
                      <DollarSign className="w-3.5 h-3.5" />
                      Cost Impact
                    </span>
                  </th>
                  <th className="py-3 px-4 w-[20%]">
                    <span className="flex items-center gap-1.5 text-agent-security font-semibold">
                      <Shield className="w-3.5 h-3.5" />
                      Security Impact
                    </span>
                  </th>
                  <th className="py-3 px-4 w-[20%]">
                    <span className="flex items-center gap-1.5 text-agent-scalability font-semibold">
                      <Activity className="w-3.5 h-3.5" />
                      Scalability Impact
                    </span>
                  </th>
                  <th className="py-3 px-3 text-center w-[8%]">Risk Severity</th>
                  <th className="py-3 px-3 text-center w-[8%]">Pareto</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border/40 font-normal">
                {filteredRows.length === 0 ? (
                  <tr>
                    <td
                      colSpan={6}
                      className="py-8 text-center text-xs text-muted"
                    >
                      No architectural decisions match your active filter criteria.
                    </td>
                  </tr>
                ) : (
                  filteredRows.map((row, idx) => {
                    const severity =
                      SEVERITY_CONFIG[row.risk_severity] || SEVERITY_CONFIG.medium;
                    return (
                      <tr
                        key={idx}
                        className="hover:bg-white/[0.03] transition-colors"
                      >
                        {/* Decision */}
                        <td className="py-3.5 px-4 font-semibold text-foreground leading-relaxed">
                          {row.decision}
                        </td>

                        {/* Cost Impact (Highlighted with financial styling) */}
                        <td className="py-3.5 px-4">
                          <div className="p-2 rounded-lg bg-agent-cost-bg/40 border border-agent-cost/20 text-agent-cost leading-relaxed">
                            {row.cost_impact}
                          </div>
                        </td>

                        {/* Security Impact */}
                        <td className="py-3.5 px-4">
                          <div className="p-2 rounded-lg bg-agent-security-bg/30 border border-agent-security/20 text-agent-security/90 leading-relaxed">
                            {row.security_impact}
                          </div>
                        </td>

                        {/* Scalability Impact */}
                        <td className="py-3.5 px-4">
                          <div className="p-2 rounded-lg bg-agent-scalability-bg/30 border border-agent-scalability/20 text-agent-scalability/90 leading-relaxed">
                            {row.scalability_impact}
                          </div>
                        </td>

                        {/* Risk Severity Badge (Clearly Highlighted) */}
                        <td className="py-3.5 px-3 text-center">
                          <span
                            className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[10px] font-bold border ${severity.badgeClass}`}
                          >
                            {row.risk_severity === "critical" && (
                              <AlertTriangle className="w-3 h-3 text-agent-security shrink-0" />
                            )}
                            {severity.label}
                          </span>
                        </td>

                        {/* Pareto Status */}
                        <td className="py-3.5 px-3 text-center">
                          {row.pareto_dominant ? (
                            <span className="inline-flex items-center gap-1 text-[10px] text-agent-judge font-bold px-2 py-0.5 rounded bg-agent-judge/10 border border-agent-judge/30">
                              <CheckCircle2 className="w-3 h-3" />
                              Optimal
                            </span>
                          ) : (
                            <span className="text-[10px] text-muted font-mono">
                              Sub-optimal
                            </span>
                          )}
                        </td>
                      </tr>
                    );
                  })
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Mandatory Engineering Mitigations Action Plan */}
      {matrix.mandatory_mitigations && matrix.mandatory_mitigations.length > 0 && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h3 className="text-sm font-semibold text-foreground flex items-center gap-2">
                <ShieldCheck className="w-4 h-4 text-agent-security" />
                Mandatory Engineering Mitigations & Action Plan
              </h3>
              <p className="text-xs text-muted mt-0.5">
                Required architectural remediation tasks. Click status to mark completion.
              </p>
            </div>

            {/* Progress Bar */}
            <div className="flex items-center gap-3">
              <span className="text-xs font-mono text-muted">
                {mitigationProgressPercent}% Resolved
              </span>
              <div className="w-24 h-2 rounded-full bg-border-subtle overflow-hidden">
                <div
                  className="h-full bg-agent-cost rounded-full transition-all duration-300"
                  style={{ width: `${mitigationProgressPercent}%` }}
                />
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {matrix.mandatory_mitigations.map((item, idx) => {
              const severity =
                SEVERITY_CONFIG[item.priority] || SEVERITY_CONFIG.medium;
              const status: MitigationStatus =
                mitigationStatuses[idx] || "pending";

              return (
                <div
                  key={idx}
                  className={`p-4 rounded-xl border bg-black/40 backdrop-blur-sm flex flex-col justify-between gap-3.5 transition-all duration-300 shadow-sm ${
                    status === "resolved"
                      ? "border-emerald-500/40 bg-emerald-500/5 opacity-80"
                      : "border-border/80 hover:border-border hover:bg-white/[0.02]"
                  }`}
                >
                  <div className="space-y-2.5">
                    <div className="flex items-center justify-between gap-3">
                      <div className="flex items-center gap-1.5 min-w-0">
                        <span className="text-[10px] uppercase font-bold tracking-wider px-1.5 py-0.5 rounded bg-white/5 border border-white/10 text-muted shrink-0">
                          REF
                        </span>
                        <span
                          className="text-xs font-mono text-muted/90 truncate max-w-[280px]"
                          title={item.decision_ref}
                        >
                          {item.decision_ref}
                        </span>
                      </div>
                      <span
                        className={`shrink-0 whitespace-nowrap px-2.5 py-0.5 rounded-full text-[10px] font-bold border ${severity.badgeClass}`}
                      >
                        {severity.label}
                      </span>
                    </div>

                    <p
                      className={`text-xs font-medium leading-relaxed ${
                        status === "resolved"
                          ? "line-through text-muted"
                          : "text-foreground"
                      }`}
                    >
                      {item.action}
                    </p>
                  </div>

                  {/* Footer with suggested owner & interactive status toggle */}
                  <div className="flex items-center justify-between pt-3 border-t border-border/40 text-[11px] gap-2">
                    <div className="flex items-center gap-1.5 text-muted min-w-0">
                      <UserCheck className="w-3.5 h-3.5 text-accent shrink-0" />
                      <span className="shrink-0 text-muted/70">Owner:</span>
                      <span className="text-foreground font-medium truncate">
                        {item.owner_suggestion || "Engineering Team"}
                      </span>
                    </div>

                    <button
                      type="button"
                      onClick={() => toggleMitigationStatus(idx)}
                      className={`shrink-0 flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-[10px] font-semibold border transition-all cursor-pointer shadow-sm ${
                        status === "resolved"
                          ? "bg-emerald-500/20 text-emerald-400 border-emerald-500/40 hover:bg-emerald-500/30"
                          : status === "in_progress"
                          ? "bg-indigo-500/20 text-indigo-300 border-indigo-500/40 hover:bg-indigo-500/30"
                          : "bg-surface-hover/80 text-muted hover:text-foreground border-border/80 hover:border-border hover:bg-surface-hover"
                      }`}
                    >
                      {status === "resolved" ? (
                        <>
                          <Check className="w-3.5 h-3.5 text-emerald-400" />
                          <span>Resolved</span>
                        </>
                      ) : status === "in_progress" ? (
                        <>
                          <Clock className="w-3.5 h-3.5 text-indigo-400 animate-spin" />
                          <span>In Progress</span>
                        </>
                      ) : (
                        <>
                          <Clock className="w-3.5 h-3.5 text-muted" />
                          <span>Pending Review</span>
                        </>
                      )}
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Consensus Points vs Unresolved Tensions */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 items-stretch">
        {/* Consensus */}
        <div className="p-5 rounded-xl border border-agent-cost/30 bg-agent-cost-bg/15 space-y-3.5 flex flex-col justify-between shadow-sm">
          <div>
            <div className="flex items-center justify-between pb-2 border-b border-agent-cost/20 mb-3">
              <span className="flex items-center gap-1.5 text-xs font-bold text-agent-cost uppercase tracking-wider">
                <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                Consensus Points
              </span>
              <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                {matrix.consensus_points?.length || 0} Agreed
              </span>
            </div>
            <ul className="space-y-2.5 text-xs text-foreground/90 leading-relaxed">
              {matrix.consensus_points && matrix.consensus_points.length > 0 ? (
                matrix.consensus_points.map((pt, i) => (
                  <li key={i} className="flex items-start gap-2.5">
                    <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 mt-1.5 shrink-0 shadow-[0_0_8px_rgba(52,211,153,0.8)]" />
                    <span className="text-foreground/90">{pt}</span>
                  </li>
                ))
              ) : (
                <li className="text-muted italic">No strict consensus reached.</li>
              )}
            </ul>
          </div>
        </div>

        {/* Unresolved Tensions */}
        <div className="p-5 rounded-xl border border-amber-500/30 bg-amber-500/10 space-y-3.5 flex flex-col justify-between shadow-sm">
          <div>
            <div className="flex items-center justify-between pb-2 border-b border-amber-500/20 mb-3">
              <span className="flex items-center gap-1.5 text-xs font-bold text-amber-400 uppercase tracking-wider">
                <AlertTriangle className="w-4 h-4 text-amber-400" />
                Unresolved Tensions
              </span>
              <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-amber-500/10 text-amber-400 border border-amber-500/20">
                {matrix.unresolved_tensions?.length || 0} Open
              </span>
            </div>
            <ul className="space-y-2.5 text-xs text-foreground/90 leading-relaxed">
              {matrix.unresolved_tensions && matrix.unresolved_tensions.length > 0 ? (
                matrix.unresolved_tensions.map((pt, i) => {
                  const colonIdx = pt.indexOf(":");
                  return (
                    <li key={i} className="flex items-start gap-2.5">
                      <span className="w-1.5 h-1.5 rounded-full bg-amber-400 mt-1.5 shrink-0 shadow-[0_0_8px_rgba(251,191,36,0.8)]" />
                      <div>
                        {colonIdx > 0 ? (
                          <>
                            <span className="font-semibold text-amber-300">
                              {pt.slice(0, colonIdx + 1)}
                            </span>
                            <span className="text-foreground/90 ml-1">
                              {pt.slice(colonIdx + 1)}
                            </span>
                          </>
                        ) : (
                          <span className="text-foreground/90">{pt}</span>
                        )}
                      </div>
                    </li>
                  );
                })
              ) : (
                <li className="text-muted italic">None recorded.</li>
              )}
            </ul>
          </div>
        </div>
      </div>

      {/* Sacrificed Metrics Chips */}
      {matrix.sacrificed_metrics && matrix.sacrificed_metrics.length > 0 && (
        <div className="space-y-2.5 pt-2">
          <span className="text-xs font-semibold text-muted uppercase tracking-wider block">
            Explicitly Sacrificed Metrics (Pareto Trade-Off Rationale)
          </span>
          <div className="flex flex-wrap gap-2">
            {matrix.sacrificed_metrics.map((metric, i) => (
              <span
                key={i}
                className="inline-flex items-center gap-1.5 px-3 py-1 rounded-lg text-xs font-mono font-medium bg-agent-security-bg text-agent-security border border-agent-security/30"
              >
                <span className="font-bold">✕</span> {metric}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
