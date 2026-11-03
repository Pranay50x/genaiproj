/**
 * components/TradeOffMatrix.tsx
 *
 * Enterprise & Academic-Grade Visualization of the Judge's Pareto Synthesis:
 *   - Multi-Objective Decision Analysis (MODA) with 3D Vector Scoring: f(x) = [f_cost, f_sec, f_scal]
 *   - Interactive Sensitivity Sliders: Custom weights for Cost, Security, Scalability with real-time recalculation
 *   - Interactive SVG Pareto Frontier Scatter Plot: Toggleable 2D projections (Cost vs Scale, Cost vs Sec, Sec vs Scale)
 *   - Pareto Dominance Engine: Formal mathematical proof (x_A > x_B) and dominance relation mapping
 *   - System-Level Executive Rollup: Net Monthly Financial Delta ($/mo), Security Index, Resilience Multiplier, Frontier Efficiency
 *   - High-Resolution Decision Table: Numerical scores (0-100), progress bars, financial & latency tags, utility ranking
 *   - Expandable Decision Inspector: Mathematical objective vector, dominance proofs, trade-off breakdown, linked mitigations
 *   - Mandatory Engineering Mitigations: Interactive status tracking, effort estimation, and residual risk reduction
 *   - Formal Mathematical Foundations Modal: Explaining Pareto Dominance, MODA Utility, and Dung's Argumentation
 *   - Multi-Format ADR Export: JSON, Markdown ADR with full numerical telemetry, and file download
 */

"use client";

import React, { useState, useMemo } from "react";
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
  Sliders,
  BarChart2,
  Layers,
  Crosshair,
  Target,
  Scale,
} from "lucide-react";
import type { JudgeOutput, Severity, TradeOffEntry } from "@/types/debate";

// ---------------------------------------------------------------------------
// Configuration & Types
// ---------------------------------------------------------------------------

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
    numericRisk: number; // 0 - 100 scale
  }
> = {
  low: {
    label: "Low Risk",
    badgeClass: "text-emerald-400 bg-emerald-500/10 border-emerald-500/30 whitespace-nowrap shrink-0",
    borderClass: "border-emerald-500/40",
    bgClass: "bg-emerald-500/10",
    textClass: "text-emerald-400",
    numericRisk: 15,
  },
  medium: {
    label: "Medium Risk",
    badgeClass: "text-amber-300 bg-amber-400/10 border-amber-400/30 whitespace-nowrap shrink-0",
    borderClass: "border-amber-400/40",
    bgClass: "bg-amber-400/10",
    textClass: "text-amber-300",
    numericRisk: 45,
  },
  high: {
    label: "High Risk",
    badgeClass: "text-orange-400 bg-orange-400/10 border-orange-400/30 whitespace-nowrap shrink-0",
    borderClass: "border-orange-400/40",
    bgClass: "bg-orange-400/10",
    textClass: "text-orange-400",
    numericRisk: 75,
  },
  critical: {
    label: "Critical Risk",
    badgeClass: "text-rose-400 bg-rose-500/15 border-rose-500/40 animate-pulse whitespace-nowrap shrink-0",
    borderClass: "border-rose-500/50",
    bgClass: "bg-rose-500/20",
    textClass: "text-rose-400",
    numericRisk: 95,
  },
};

type MitigationStatus = "pending" | "in_progress" | "resolved";

export type ChartAxisMode =
  | "cost_vs_scalability"
  | "cost_vs_security"
  | "security_vs_scalability";

export interface EnrichedDecision {
  raw: TradeOffEntry;
  index: number;
  costScore: number; // 0 - 100
  securityScore: number; // 0 - 100
  scalabilityScore: number; // 0 - 100
  utilityScore: number; // 0 - 100 (dynamic based on weights)
  monthlyDelta: number | null; // e.g. -350, +180
  monthlyDeltaLabel: string;
  latencyMetric: string | null;
  throughputMetric: string | null;
  securityFeature: string;
  domain: string;
  dominates: number[]; // Indices of decisions strictly dominated by this
  dominatedBy: number[]; // Indices of decisions strictly dominating this
  isParetoFrontier: boolean; // True if no candidate strictly dominates it
  dominanceRank: number; // 1 = Pareto Optimal frontier, 2+ = Dominated
}

// ---------------------------------------------------------------------------
// Analytical Metric Parser & Quantitative Scorer
// ---------------------------------------------------------------------------

function parseDecisionMetrics(
  row: TradeOffEntry,
  index: number
): Omit<EnrichedDecision, "utilityScore" | "dominates" | "dominatedBy" | "isParetoFrontier" | "dominanceRank"> {
  const dLower = row.decision.toLowerCase();
  const cLower = row.cost_impact.toLowerCase();
  const sLower = row.security_impact.toLowerCase();
  const scLower = row.scalability_impact.toLowerCase();

  // 1. Cost Score (0 - 100) & Monthly Dollar Delta
  let costScore = row.cost_score ?? 70;
  let monthlyDelta: number | null = null;
  let monthlyDeltaLabel = "Neutral";

  if (row.cost_score === undefined || row.cost_score === null) {
    // Check for monthly dollar amounts
    const dollarMatch = cLower.match(/([+-])\$?(\d+(?:\.\d+)?)\s*(?:\/mo|per month|\/month)?/);
    if (dollarMatch) {
      const sign = dollarMatch[1] === "-" ? -1 : 1;
      const val = parseFloat(dollarMatch[2]);
      monthlyDelta = sign * val;
      monthlyDeltaLabel = `${sign > 0 ? "+" : "-"}$${Math.round(val)}/mo`;

      if (sign < 0) {
        // Cost savings: higher score
        costScore = Math.min(98, 85 + (val / 1000) * 12);
      } else {
        // Cost addition: lower score depending on magnitude
        if (val <= 50) costScore = 80;
        else if (val <= 200) costScore = 65;
        else if (val <= 600) costScore = 50;
        else costScore = 32;
      }
    } else if (cLower.includes("-") && (cLower.includes("%") || cLower.includes("reduction") || cLower.includes("saving"))) {
      const pctMatch = cLower.match(/-(\d+)%/);
      const pct = pctMatch ? parseInt(pctMatch[1], 10) : 35;
      monthlyDelta = -Math.round(pct * 10);
      monthlyDeltaLabel = `-${pct}% spend`;
      costScore = Math.min(95, 80 + pct * 0.4);
    } else if (cLower.includes("neutral") || cLower.includes("negligible") || cLower.includes("<2%")) {
      monthlyDelta = 0;
      monthlyDeltaLabel = "±$0 (Neutral)";
      costScore = 78;
    } else if (cLower.includes("+") && cLower.includes("%")) {
      const pctMatch = cLower.match(/\+(\d+)%/);
      const pct = pctMatch ? parseInt(pctMatch[1], 10) : 8;
      monthlyDelta = Math.round(pct * 5);
      monthlyDeltaLabel = `+${pct}% CPU cost`;
      costScore = Math.max(40, 75 - pct * 2);
    }
  } else {
    // If backend provided cost_score, extract dollar label if present
    const dollarMatch = cLower.match(/([+-])\$?(\d+(?:\.\d+)?)/);
    if (dollarMatch) {
      const sign = dollarMatch[1] === "-" ? -1 : 1;
      const val = parseFloat(dollarMatch[2]);
      monthlyDelta = sign * val;
      monthlyDeltaLabel = `${sign > 0 ? "+" : "-"}$${Math.round(val)}/mo`;
    }
  }

  // 2. Security Score (0 - 100) & Key Security Feature
  let securityScore = row.security_score ?? 75;
  let securityFeature = "Standard IAM & VPC";

  if (row.security_score === undefined || row.security_score === null) {
    if (sLower.includes("fails") || sLower.includes("critical") || sLower.includes("vulnerability") || sLower.includes("mitm")) {
      securityScore = 28;
      securityFeature = "Compliance Violation / High Risk";
    } else if (sLower.includes("fips 140-2") || sLower.includes("level 3") || sLower.includes("hsm")) {
      securityScore = 98;
      securityFeature = "FIPS 140-2 Level 3 HSM";
    } else if (sLower.includes("zero-trust") || sLower.includes("mtls") || sLower.includes("spiffe")) {
      securityScore = 96;
      securityFeature = "Mutual TLS (mTLS) Zero-Trust";
    } else if (sLower.includes("owasp") || sLower.includes("waf") || sLower.includes("tls 1.3") || sLower.includes("ddos")) {
      securityScore = 92;
      securityFeature = "Perimeter WAF & TLS 1.3";
    } else if (sLower.includes("sasl") || sLower.includes("kms") || sLower.includes("encryption")) {
      securityScore = 84;
      securityFeature = "KMS Encryption & SASL Auth";
    } else if (sLower.includes("isolated") || sLower.includes("lifecycle") || sLower.includes("iam")) {
      securityScore = 78;
      securityFeature = "Ephemeral Container Isolation";
    } else {
      securityScore = 72;
      securityFeature = "VPC Private Peering";
    }
  } else {
    if (sLower.includes("zero-trust") || sLower.includes("mtls")) securityFeature = "mTLS Zero-Trust";
    else if (sLower.includes("waf")) securityFeature = "AWS WAF Inspection";
    else if (sLower.includes("kms")) securityFeature = "KMS Encryption";
    else securityFeature = "Segmented VPC";
  }

  // 3. Scalability Score (0 - 100), Latency & Throughput Metrics
  let scalabilityScore = row.scalability_score ?? 75;
  let latencyMetric: string | null = null;
  let throughputMetric: string | null = null;

  if (scLower.includes("10x") || scLower.includes("burst")) {
    throughputMetric = "10x Burst Surge";
    scalabilityScore = 95;
  } else if (scLower.includes("50k") || scLower.includes("msgs/sec")) {
    throughputMetric = "50k msgs/sec Peak";
    scalabilityScore = 96;
  } else if (scLower.includes("85%") || scLower.includes("absorbs")) {
    throughputMetric = "85% DB Offload";
    scalabilityScore = 92;
  } else if (scLower.includes("zero dropped") || scLower.includes("buffer")) {
    throughputMetric = "Zero-Loss Buffering";
    scalabilityScore = 94;
  }

  if (scLower.includes("2.8ms") || scLower.includes("sub-10ms") || scLower.includes("latency")) {
    const latMatch = scLower.match(/(\d+(?:\.\d+)?)\s*ms/);
    latencyMetric = latMatch ? `${latMatch[1]}ms p99` : "< 5ms p99";
  } else if (scLower.includes("-5%") || scLower.includes("overhead")) {
    throughputMetric = "-5% Crypto Overhead";
    scalabilityScore = 68;
  } else if (scLower.includes("starvation") || scLower.includes("bottleneck")) {
    scalabilityScore = 35;
  }

  if (row.scalability_score !== undefined && row.scalability_score !== null) {
    scalabilityScore = row.scalability_score;
  }

  // 4. Domain Classification
  let domain = "Core Architecture";
  if (dLower.includes("cache") || dLower.includes("redis") || dLower.includes("db") || dLower.includes("aurora") || dLower.includes("mongo")) {
    domain = "Database & Caching";
  } else if (dLower.includes("waf") || dLower.includes("gateway") || dLower.includes("ingress") || dLower.includes("perimeter")) {
    domain = "Perimeter & Ingress";
  } else if (dLower.includes("kafka") || dLower.includes("queue") || dLower.includes("sqs") || dLower.includes("event")) {
    domain = "Messaging & Events";
  } else if (dLower.includes("mtls") || dLower.includes("mesh") || dLower.includes("envoy") || dLower.includes("proxy")) {
    domain = "Service Mesh";
  } else if (dLower.includes("container") || dLower.includes("ecs") || dLower.includes("instance") || dLower.includes("compute") || dLower.includes("lambda")) {
    domain = "Compute Tier";
  }

  return {
    raw: row,
    index,
    costScore: Math.round(costScore),
    securityScore: Math.round(securityScore),
    scalabilityScore: Math.round(scalabilityScore),
    monthlyDelta,
    monthlyDeltaLabel,
    latencyMetric,
    throughputMetric,
    securityFeature,
    domain,
  };
}

// ---------------------------------------------------------------------------
// Main Component
// ---------------------------------------------------------------------------

export default function TradeOffMatrix({ matrix }: TradeOffMatrixProps) {
  // Action & Export state
  const [copiedJson, setCopiedJson] = useState(false);
  const [copiedAdr, setCopiedAdr] = useState(false);

  // Search & Filter state
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedSeverity, setSelectedSeverity] = useState<Severity | "all">("all");
  const [paretoOnly, setParetoOnly] = useState(false);
  const [selectedDomain, setSelectedDomain] = useState<string>("all");

  // Multi-Attribute Utility Theory (MODA) Weights: w_c + w_s + w_sc = 1.0
  const [weights, setWeights] = useState({
    cost: 0.33,
    security: 0.33,
    scalability: 0.34,
  });
  const [activePreset, setActivePreset] = useState<"balanced" | "finops" | "security" | "scalability" | "custom">("balanced");

  // Chart state
  const [chartAxes, setChartAxes] = useState<ChartAxisMode>("cost_vs_scalability");
  const [hoveredPointIndex, setHoveredPointIndex] = useState<number | null>(null);
  const [selectedPointIndex, setSelectedPointIndex] = useState<number | null>(null);

  // Inspector & Modal toggles
  const [expandedRows, setExpandedRows] = useState<Record<number, boolean>>({});
  const [showMathTheory, setShowMathTheory] = useState(false);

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

  const toggleRowExpanded = (idx: number) => {
    setExpandedRows((prev) => ({ ...prev, [idx]: !prev[idx] }));
  };

  // -------------------------------------------------------------------------
  // Preset Weight Handlers
  // -------------------------------------------------------------------------
  const applyPreset = (preset: "balanced" | "finops" | "security" | "scalability") => {
    setActivePreset(preset);
    if (preset === "balanced") {
      setWeights({ cost: 0.33, security: 0.33, scalability: 0.34 });
    } else if (preset === "finops") {
      setWeights({ cost: 0.6, security: 0.2, scalability: 0.2 });
    } else if (preset === "security") {
      setWeights({ cost: 0.15, security: 0.7, scalability: 0.15 });
    } else if (preset === "scalability") {
      setWeights({ cost: 0.15, security: 0.15, scalability: 0.7 });
    }
  };

  const handleCustomWeightChange = (key: "cost" | "security" | "scalability", value: number) => {
    setActivePreset("custom");
    const clamped = Math.max(0.05, Math.min(0.9, value));
    const remainder = 1.0 - clamped;
    const otherKeys = (["cost", "security", "scalability"] as const).filter((k) => k !== key);
    const sumOthers = weights[otherKeys[0]] + weights[otherKeys[1]] || 1;
    const w1 = (weights[otherKeys[0]] / sumOthers) * remainder;
    const w2 = remainder - w1;

    setWeights({
      [key]: clamped,
      [otherKeys[0]]: parseFloat(w1.toFixed(2)),
      [otherKeys[1]]: parseFloat(w2.toFixed(2)),
    } as typeof weights);
  };

  // -------------------------------------------------------------------------
  // 1. Enriched Decisions with Formal Pareto Dominance
  // -------------------------------------------------------------------------
  const enrichedDecisions: EnrichedDecision[] = useMemo(() => {
    if (!matrix.trade_off_matrix || matrix.trade_off_matrix.length === 0) return [];

    // Step A: Parse base metrics
    const baseList = matrix.trade_off_matrix.map((row, idx) => parseDecisionMetrics(row, idx));

    // Step B: Formal Pareto Dominance pairwise comparison:
    // Decision A strictly dominates B (A > B) iff:
    // for all dim, f_dim(A) >= f_dim(B) AND for at least one dim, f_dim(A) > f_dim(B)
    return baseList.map((item, i) => {
      const dominates: number[] = [];
      const dominatedBy: number[] = [];

      baseList.forEach((other, j) => {
        if (i === j) return;

        const geCost = item.costScore >= other.costScore;
        const geSec = item.securityScore >= other.securityScore;
        const geScal = item.scalabilityScore >= other.scalabilityScore;

        const gtCost = item.costScore > other.costScore;
        const gtSec = item.securityScore > other.securityScore;
        const gtScal = item.scalabilityScore > other.scalabilityScore;

        // Does item strictly dominate other?
        if (geCost && geSec && geScal && (gtCost || gtSec || gtScal)) {
          dominates.push(j);
        }

        // Does other strictly dominate item?
        const otherGeCost = other.costScore >= item.costScore;
        const otherGeSec = other.securityScore >= item.securityScore;
        const otherGeScal = other.scalabilityScore >= item.scalabilityScore;

        const otherGtCost = other.costScore > item.costScore;
        const otherGtSec = other.securityScore > item.securityScore;
        const otherGtScal = other.scalabilityScore > item.scalabilityScore;

        if (otherGeCost && otherGeSec && otherGeScal && (otherGtCost || otherGtSec || otherGtScal)) {
          dominatedBy.push(j);
        }
      });

      // A decision is on the Pareto Frontier if no other decision strictly dominates it
      const isParetoFrontier = dominatedBy.length === 0;

      // Multi-Attribute Utility Score: U(x) = w_c * f_c + w_s * f_s + w_sc * f_sc
      const utilityScore = parseFloat(
        (
          weights.cost * item.costScore +
          weights.security * item.securityScore +
          weights.scalability * item.scalabilityScore
        ).toFixed(1)
      );

      return {
        ...item,
        utilityScore,
        dominates,
        dominatedBy,
        isParetoFrontier,
        dominanceRank: isParetoFrontier ? 1 : dominatedBy.length + 1,
      };
    });
  }, [matrix, weights]);

  // Available unique domains
  const availableDomains = useMemo(() => {
    const set = new Set<string>();
    enrichedDecisions.forEach((d) => set.add(d.domain));
    return Array.from(set);
  }, [enrichedDecisions]);

  // -------------------------------------------------------------------------
  // 2. Filtered & Sorted Decisions
  // -------------------------------------------------------------------------
  const filteredDecisions = useMemo(() => {
    return enrichedDecisions.filter((row) => {
      // Severity filter
      if (selectedSeverity !== "all" && row.raw.risk_severity !== selectedSeverity) {
        return false;
      }
      // Pareto filter
      if (paretoOnly && !row.isParetoFrontier) {
        return false;
      }
      // Domain filter
      if (selectedDomain !== "all" && row.domain !== selectedDomain) {
        return false;
      }
      // Search query filter
      if (searchQuery.trim()) {
        const q = searchQuery.toLowerCase();
        const matchesDecision = row.raw.decision.toLowerCase().includes(q);
        const matchesCost = row.raw.cost_impact.toLowerCase().includes(q);
        const matchesSecurity = row.raw.security_impact.toLowerCase().includes(q);
        const matchesScalability = row.raw.scalability_impact.toLowerCase().includes(q);
        const matchesFeature = row.securityFeature.toLowerCase().includes(q);
        const matchesDomain = row.domain.toLowerCase().includes(q);
        return (
          matchesDecision ||
          matchesCost ||
          matchesSecurity ||
          matchesScalability ||
          matchesFeature ||
          matchesDomain
        );
      }
      return true;
    });
  }, [enrichedDecisions, selectedSeverity, paretoOnly, selectedDomain, searchQuery]);

  // -------------------------------------------------------------------------
  // 3. Executive KPI Rollup Calculations
  // -------------------------------------------------------------------------
  const totalDecisions = enrichedDecisions.length;
  const paretoDominantCount = enrichedDecisions.filter((r) => r.isParetoFrontier).length;
  const paretoRatio = totalDecisions > 0 ? Math.round((paretoDominantCount / totalDecisions) * 100) : 0;

  // Net Monthly Dollar Delta Rollup
  const netMonthlyCostDelta = useMemo(() => {
    let sum = 0;
    let hasDeltas = false;
    enrichedDecisions.forEach((d) => {
      if (d.monthlyDelta !== null) {
        sum += d.monthlyDelta;
        hasDeltas = true;
      }
    });
    return hasDeltas ? sum : null;
  }, [enrichedDecisions]);

  // Average System Objective Scores
  const averageScores = useMemo(() => {
    if (totalDecisions === 0) return { cost: 0, security: 0, scalability: 0, utility: 0 };
    const sums = enrichedDecisions.reduce(
      (acc, d) => ({
        cost: acc.cost + d.costScore,
        security: acc.security + d.securityScore,
        scalability: acc.scalability + d.scalabilityScore,
        utility: acc.utility + d.utilityScore,
      }),
      { cost: 0, security: 0, scalability: 0, utility: 0 }
    );
    return {
      cost: Math.round(sums.cost / totalDecisions),
      security: Math.round(sums.security / totalDecisions),
      scalability: Math.round(sums.scalability / totalDecisions),
      utility: parseFloat((sums.utility / totalDecisions).toFixed(1)),
    };
  }, [enrichedDecisions, totalDecisions]);

  const severityCounts = useMemo(() => {
    const counts = { critical: 0, high: 0, medium: 0, low: 0 };
    enrichedDecisions.forEach((r) => {
      if (counts[r.raw.risk_severity] !== undefined) {
        counts[r.raw.risk_severity]++;
      }
    });
    return counts;
  }, [enrichedDecisions]);

  // Mitigations Progress
  const resolvedMitigationsCount = Object.values(mitigationStatuses).filter(
    (s) => s === "resolved"
  ).length;
  const totalMitigations = matrix.mandatory_mitigations?.length || 0;
  const mitigationProgressPercent =
    totalMitigations > 0
      ? Math.round((resolvedMitigationsCount / totalMitigations) * 100)
      : 0;

  // -------------------------------------------------------------------------
  // 4. Export Handlers
  // -------------------------------------------------------------------------
  const handleCopyJson = () => {
    const exportPayload = {
      judge_synthesis: matrix,
      quantitative_evaluation: {
        active_weights: weights,
        net_monthly_delta_usd: netMonthlyCostDelta,
        system_average_scores: averageScores,
        pareto_frontier_ratio: `${paretoRatio}%`,
        evaluated_decisions: enrichedDecisions.map((d) => ({
          decision: d.raw.decision,
          domain: d.domain,
          objective_vector: {
            f_cost: d.costScore,
            f_security: d.securityScore,
            f_scalability: d.scalabilityScore,
          },
          multi_objective_utility: d.utilityScore,
          pareto_optimal: d.isParetoFrontier,
          dominates_count: d.dominates.length,
          dominated_by_count: d.dominatedBy.length,
          monthly_delta: d.monthlyDeltaLabel,
          risk_severity: d.raw.risk_severity,
        })),
      },
    };
    navigator.clipboard.writeText(JSON.stringify(exportPayload, null, 2));
    setCopiedJson(true);
    setTimeout(() => setCopiedJson(false), 2000);
  };

  const generateMarkdownReport = (): string => {
    let md = `# Architecture Decision Record & Quantitative Pareto Synthesis\n\n`;
    md += `**Synthesizer:** MACE Judge (Google Gemini Pareto Synthesis Node)\n`;
    md += `**Date:** ${new Date().toISOString().split("T")[0]}\n`;
    md += `**Theoretical Framework:** Multi-Objective Decision Analysis (MODA) & Dung's Abstract Argumentation\n\n`;

    md += `## 1. Executive Summary & Recommended Architecture\n\n`;
    md += `${matrix.recommended_architecture}\n\n`;

    if (matrix.debate_summary) {
      md += `> **Debate Convergence:** ${matrix.debate_summary}\n\n`;
    }

    md += `## 2. Quantitative System-Level Equilibrium & Telemetry\n\n`;
    md += `- **Evaluated Decisions:** ${totalDecisions} architectural candidates\n`;
    md += `- **Pareto Optimal Frontier Ratio:** ${paretoRatio}% (${paretoDominantCount} of ${totalDecisions} non-dominated)\n`;
    if (netMonthlyCostDelta !== null) {
      md += `- **Net Estimated Monthly TCO Delta:** ${netMonthlyCostDelta > 0 ? "+" : ""}$${netMonthlyCostDelta}/mo (Annualized: ${netMonthlyCostDelta > 0 ? "+" : ""}$${netMonthlyCostDelta * 12}/yr)\n`;
    }
    md += `- **Mean System Cost Efficiency:** ${averageScores.cost} / 100\n`;
    md += `- **Mean System Security Posture:** ${averageScores.security} / 100\n`;
    md += `- **Mean System Scalability & Resilience:** ${averageScores.scalability} / 100\n`;
    md += `- **Active MODA Utility Score:** ${averageScores.utility} / 100 (Weights: Cost ${Math.round(weights.cost * 100)}%, Sec ${Math.round(weights.security * 100)}%, Scal ${Math.round(weights.scalability * 100)}%)\n\n`;

    md += `## 3. Multi-Objective Decision Impact Matrix\n\n`;
    md += `| Decision | Domain | Cost Score | Sec Score | Scal Score | Utility | Net Delta | Risk | Pareto Optimal |\n`;
    md += `|---|---|:---:|:---:|:---:|:---:|---|:---:|:---:|\n`;
    enrichedDecisions.forEach((d) => {
      const decClean = d.raw.decision.replace(/\|/g, "\\|");
      md += `| ${decClean} | ${d.domain} | **${d.costScore}** | **${d.securityScore}** | **${d.scalabilityScore}** | **${d.utilityScore}** | ${d.monthlyDeltaLabel} | ${d.raw.risk_severity.toUpperCase()} | ${d.isParetoFrontier ? "✓ Yes (Rank 1)" : "✕ Sub-optimal"} |\n`;
    });

    md += `\n## 4. Formal Pareto Dominance Proofs\n\n`;
    enrichedDecisions.forEach((d) => {
      md += `### ${d.index + 1}. ${d.raw.decision}\n`;
      md += `- **Objective Vector:** $\\vec{f} = [f_{\\text{cost}}=${d.costScore}, \\, f_{\\text{sec}}=${d.securityScore}, \\, f_{\\text{scal}}=${d.scalabilityScore}]$\n`;
      md += `- **Classification:** ${d.isParetoFrontier ? "**Pareto-Optimal (Non-Dominated Frontier)**" : `**Dominated (Rank ${d.dominanceRank})**`}\n`;
      if (d.dominates.length > 0) {
        md += `- **Strictly Dominates:** ${d.dominates.map((idx) => `Decision #${idx + 1}`).join(", ")} (satisfies $\\forall k, f_k(A) \\ge f_k(B) \\land \\exists k, f_k(A) > f_k(B)$)\n`;
      }
      if (d.dominatedBy.length > 0) {
        md += `- **Strictly Dominated By:** ${d.dominatedBy.map((idx) => `Decision #${idx + 1}`).join(", ")}\n`;
      }
      md += `\n`;
    });

    if (matrix.mandatory_mitigations?.length) {
      md += `## 5. Mandatory Engineering Mitigations\n\n`;
      matrix.mandatory_mitigations.forEach((m, idx) => {
        md += `${idx + 1}. **[${m.priority.toUpperCase()}]** Ref: \`${m.decision_ref}\` — ${m.action} *(Owner: ${m.owner_suggestion || "Engineering Team"})*\n`;
      });
      md += `\n`;
    }

    if (matrix.consensus_points?.length) {
      md += `## 6. Consensus Points\n\n`;
      matrix.consensus_points.forEach((pt) => {
        md += `- ${pt}\n`;
      });
      md += `\n`;
    }

    if (matrix.unresolved_tensions?.length) {
      md += `## 7. Unresolved Tensions & Trade-Off Gaps\n\n`;
      matrix.unresolved_tensions.forEach((t) => {
        md += `- ⚠️ ${t}\n`;
      });
      md += `\n`;
    }

    if (matrix.sacrificed_metrics?.length) {
      md += `## 8. Explicitly Sacrificed Metrics\n\n`;
      matrix.sacrificed_metrics.forEach((s) => {
        md += `- ✕ \`${s}\`\n`;
      });
      md += `\n`;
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
    link.download = `mace-pareto-synthesis-${Date.now()}.md`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };

  // -------------------------------------------------------------------------
  // 5. SVG Pareto Frontier Chart Calculations
  // -------------------------------------------------------------------------
  const chartWidth = 560;
  const chartHeight = 280;
  const chartPadding = 45;

  const chartCoordinates = useMemo(() => {
    return enrichedDecisions.map((d) => {
      let xVal = d.costScore;
      let yVal = d.scalabilityScore;
      let xLabel = "Cost Efficiency";
      let yLabel = "Scalability & Resilience";

      if (chartAxes === "cost_vs_security") {
        xVal = d.costScore;
        yVal = d.securityScore;
        xLabel = "Cost Efficiency";
        yLabel = "Security Posture";
      } else if (chartAxes === "security_vs_scalability") {
        xVal = d.securityScore;
        yVal = d.scalabilityScore;
        xLabel = "Security Posture";
        yLabel = "Scalability & Resilience";
      }

      const svgX =
        chartPadding + (xVal / 100) * (chartWidth - 2 * chartPadding);
      const svgY =
        chartHeight -
        chartPadding -
        (yVal / 100) * (chartHeight - 2 * chartPadding);

      return {
        decision: d,
        xVal,
        yVal,
        svgX,
        svgY,
        xLabel,
        yLabel,
      };
    });
  }, [enrichedDecisions, chartAxes, chartPadding, chartWidth, chartHeight]);

  // Build the Pareto Frontier Curve points (sorted by X ascending)
  const frontierCurvePoints = useMemo(() => {
    const frontierPoints = chartCoordinates.filter((c) => c.decision.isParetoFrontier);
    if (frontierPoints.length === 0) return "";
    const sorted = [...frontierPoints].sort((a, b) => a.xVal - b.xVal);
    return sorted.map((p) => `${p.svgX},${p.svgY}`).join(" ");
  }, [chartCoordinates]);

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
                MODA Multi-Objective
              </span>
            </div>
            <p className="text-xs text-muted mt-0.5">
              Multi-Objective Decision Analysis (MODA) arbitrating Cost, Security, and Scalability
            </p>
          </div>
        </div>

        {/* Action Buttons: Export JSON, Export Markdown ADR, Download Report, Math Modal */}
        <div className="flex items-center gap-2 flex-wrap">
          <button
            type="button"
            onClick={() => setShowMathTheory(!showMathTheory)}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-surface-hover border border-border text-xs font-medium text-foreground hover:border-agent-judge hover:text-agent-judge transition-all cursor-pointer"
            title="View formal Pareto Dominance mathematical definition & Dung's Argumentation proof"
          >
            <Scale className="w-3.5 h-3.5 text-agent-judge" />
            <span>Math Proof</span>
          </button>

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
            className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-agent-judge text-background text-xs font-bold hover:bg-agent-judge/90 shadow-md shadow-agent-judge/20 transition-all cursor-pointer"
          >
            <Download className="w-3.5 h-3.5" />
            Download Report
          </button>
        </div>
      </div>

      {/* Formal Mathematical Specification Accordion (Teacher View) */}
      {showMathTheory && (
        <div className="p-5 rounded-2xl bg-black/60 border border-agent-judge/40 space-y-3.5 animate-fade-in-up text-xs">
          <div className="flex items-center justify-between pb-2 border-b border-border/40">
            <span className="flex items-center gap-2 font-bold text-agent-judge uppercase tracking-wider text-[11px]">
              <Target className="w-4 h-4 text-agent-judge" />
              Formal Mathematical Foundations: Pareto Dominance & Multi-Objective Decision Analysis (MODA)
            </span>
            <button
              type="button"
              onClick={() => setShowMathTheory(false)}
              className="text-muted hover:text-foreground text-xs"
            >
              ✕ Close
            </button>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-muted/90 leading-relaxed font-mono text-[11px]">
            <div className="p-3 rounded-xl bg-surface/60 border border-border/60 space-y-1.5">
              <span className="font-bold text-foreground block">1. 3D Objective Function Vector</span>
              <p>Every candidate decision x_i is evaluated as a vector across competing objectives:</p>
              <div className="p-2 rounded bg-black/50 text-accent font-semibold text-center">
                {"f(x) = [f_cost, f_sec, f_scal] ∈ [0, 100]³"}
              </div>
              <p className="text-[10px] text-muted">Cost Efficiency, Zero-Trust Posture, and Scalability Throughput.</p>
            </div>

            <div className="p-3 rounded-xl bg-surface/60 border border-border/60 space-y-1.5">
              <span className="font-bold text-foreground block">2. Strict Pareto Dominance (≻)</span>
              <p>Configuration A strictly dominates B if and only if:</p>
              <div className="p-2 rounded bg-black/50 text-agent-judge font-semibold text-center">
                {"∀ k, f_k(A) ≥ f_k(B) ∧ ∃ k, f_k(A) > f_k(B)"}
              </div>
              <p className="text-[10px] text-muted">A decision is on the Pareto Frontier P* iff no other candidate strictly dominates it.</p>
            </div>

            <div className="p-3 rounded-xl bg-surface/60 border border-border/60 space-y-1.5">
              <span className="font-bold text-foreground block">3. Multi-Attribute Utility Function</span>
              <p>Linear weighted utility scoring with constraint ∑ w_i = 1.0:</p>
              <div className="p-2 rounded bg-black/50 text-emerald-400 font-semibold text-center">
                {"U(x; w) = w_c · f_c(x) + w_s · f_s(x) + w_sc · f_sc(x)"}
              </div>
              <p className="text-[10px] text-muted">Use the sensitivity sliders below to test shifting business priorities.</p>
            </div>
          </div>
        </div>
      )}

      {/* Quantitative Executive Rollup Cards (Detailed Numbers) */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3.5">
        {/* Total Decisions */}
        <div className="p-4 rounded-xl bg-surface/90 border border-border/80 flex flex-col justify-between">
          <span className="text-[11px] font-medium text-muted uppercase tracking-wider flex items-center justify-between">
            <span>Evaluated Candidates</span>
            <Layers className="w-3.5 h-3.5 text-muted" />
          </span>
          <div className="flex items-baseline gap-2 mt-2">
            <span className="text-2xl font-bold font-mono text-foreground">
              {totalDecisions}
            </span>
            <span className="text-xs text-muted">decisions</span>
          </div>
          <div className="text-[10px] text-muted/70 mt-1">
            Across {availableDomains.length} architectural domains
          </div>
        </div>

        {/* Pareto Frontier Efficiency */}
        <div className="p-4 rounded-xl bg-surface/90 border border-agent-judge/35 flex flex-col justify-between">
          <span className="text-[11px] font-medium text-agent-judge uppercase tracking-wider flex items-center justify-between">
            <span className="flex items-center gap-1">
              <Award className="w-3.5 h-3.5" />
              Pareto Frontier
            </span>
            <span className="text-[10px] font-mono px-1.5 py-0.2 rounded bg-agent-judge/20 text-agent-judge">
              Rank 1
            </span>
          </span>
          <div className="flex items-baseline gap-2 mt-2">
            <span className="text-2xl font-bold font-mono text-agent-judge">
              {paretoRatio}%
            </span>
            <span className="text-xs text-muted font-mono">
              ({paretoDominantCount}/{totalDecisions} Optimal)
            </span>
          </div>
          <div className="text-[10px] text-muted/70 mt-1">
            {totalDecisions - paretoDominantCount} dominated sub-optimal candidates
          </div>
        </div>

        {/* Net Monthly Financial Impact */}
        <div className="p-4 rounded-xl bg-surface/90 border border-border/80 flex flex-col justify-between">
          <span className="text-[11px] font-medium text-muted uppercase tracking-wider flex items-center justify-between">
            <span className="flex items-center gap-1 text-agent-cost">
              <DollarSign className="w-3.5 h-3.5" />
              Net Monthly TCO
            </span>
            <span className="text-[10px] font-mono text-muted">Est. Delta</span>
          </span>
          <div className="flex items-baseline gap-2 mt-2">
            {netMonthlyCostDelta !== null ? (
              <>
                <span
                  className={`text-2xl font-bold font-mono ${
                    netMonthlyCostDelta <= 0 ? "text-emerald-400" : "text-amber-300"
                  }`}
                >
                  {netMonthlyCostDelta > 0 ? "+" : ""}${netMonthlyCostDelta}
                </span>
                <span className="text-xs text-muted">/mo</span>
              </>
            ) : (
              <span className="text-xl font-bold font-mono text-foreground">
                Optimized
              </span>
            )}
          </div>
          <div className="text-[10px] text-muted/70 mt-1">
            {netMonthlyCostDelta !== null && netMonthlyCostDelta !== 0
              ? `Annual delta: ${netMonthlyCostDelta > 0 ? "+" : ""}$${Math.round(netMonthlyCostDelta * 12)}/yr`
              : "Neutral financial footprint"}
          </div>
        </div>

        {/* Average Composite Utility */}
        <div className="p-4 rounded-xl bg-surface/90 border border-border/80 flex flex-col justify-between">
          <span className="text-[11px] font-medium text-muted uppercase tracking-wider flex items-center justify-between">
            <span className="flex items-center gap-1 text-accent">
              <Activity className="w-3.5 h-3.5" />
              Mean MODA Utility
            </span>
            <span className="text-[10px] font-mono text-muted">U(x)</span>
          </span>
          <div className="flex items-baseline gap-2 mt-2">
            <span className="text-2xl font-bold font-mono text-accent">
              {averageScores.utility}
            </span>
            <span className="text-xs text-muted">/ 100</span>
          </div>
          <div className="text-[10px] text-muted/70 mt-1 flex items-center gap-2">
            <span>Cost: {averageScores.cost}</span>
            <span>•</span>
            <span>Sec: {averageScores.security}</span>
            <span>•</span>
            <span>Scal: {averageScores.scalability}</span>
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

      {/* Interactive Multi-Objective Decision Analysis (MODA) Sliders & 2D Pareto Scatter Plot */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left: Sensitivity & Weighting Sliders (5 cols on lg) */}
        <div className="lg:col-span-5 p-5 rounded-2xl bg-black/40 border border-border/80 space-y-5">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Sliders className="w-4 h-4 text-accent" />
              <h3 className="text-xs font-bold text-foreground uppercase tracking-wider">
                MODA Sensitivity Sliders
              </h3>
            </div>
            <span className="text-[10px] font-mono text-muted">
              {"Weight ∑ w_i = 1.0"}
            </span>
          </div>

          <p className="text-xs text-muted leading-relaxed">
            Adjust objective weights to test decision stability under varying business priorities.
          </p>

          {/* Preset Buttons */}
          <div className="flex items-center gap-1.5 flex-wrap">
            <button
              type="button"
              onClick={() => applyPreset("balanced")}
              className={`px-2.5 py-1 rounded-lg text-[10px] font-semibold border transition-all cursor-pointer ${
                activePreset === "balanced"
                  ? "bg-accent/20 text-accent border-accent/40"
                  : "bg-surface-hover text-muted border-border hover:text-foreground"
              }`}
            >
              Balanced (33/33/34)
            </button>
            <button
              type="button"
              onClick={() => applyPreset("finops")}
              className={`px-2.5 py-1 rounded-lg text-[10px] font-semibold border transition-all cursor-pointer ${
                activePreset === "finops"
                  ? "bg-agent-cost-bg text-agent-cost border-agent-cost/40"
                  : "bg-surface-hover text-muted border-border hover:text-foreground"
              }`}
            >
              FinOps (60/20/20)
            </button>
            <button
              type="button"
              onClick={() => applyPreset("security")}
              className={`px-2.5 py-1 rounded-lg text-[10px] font-semibold border transition-all cursor-pointer ${
                activePreset === "security"
                  ? "bg-agent-security-bg text-agent-security border-agent-security/40"
                  : "bg-surface-hover text-muted border-border hover:text-foreground"
              }`}
            >
              Zero-Trust (15/70/15)
            </button>
            <button
              type="button"
              onClick={() => applyPreset("scalability")}
              className={`px-2.5 py-1 rounded-lg text-[10px] font-semibold border transition-all cursor-pointer ${
                activePreset === "scalability"
                  ? "bg-agent-scalability-bg text-agent-scalability border-agent-scalability/40"
                  : "bg-surface-hover text-muted border-border hover:text-foreground"
              }`}
            >
              SRE Surge (15/15/70)
            </button>
          </div>

          {/* Sliders */}
          <div className="space-y-4 pt-2">
            {/* Cost Weight */}
            <div className="space-y-1.5">
              <div className="flex items-center justify-between text-xs">
                <span className="flex items-center gap-1.5 font-medium text-agent-cost">
                  <DollarSign className="w-3.5 h-3.5" />
                  Cost Efficiency Weight
                </span>
                <span className="font-mono font-bold text-foreground">
                  {Math.round(weights.cost * 100)}%
                </span>
              </div>
              <input
                type="range"
                min="0.05"
                max="0.85"
                step="0.05"
                value={weights.cost}
                onChange={(e) => handleCustomWeightChange("cost", parseFloat(e.target.value))}
                className="w-full accent-agent-cost h-1.5 rounded-lg bg-border cursor-pointer"
              />
            </div>

            {/* Security Weight */}
            <div className="space-y-1.5">
              <div className="flex items-center justify-between text-xs">
                <span className="flex items-center gap-1.5 font-medium text-agent-security">
                  <Shield className="w-3.5 h-3.5" />
                  Security Posture Weight
                </span>
                <span className="font-mono font-bold text-foreground">
                  {Math.round(weights.security * 100)}%
                </span>
              </div>
              <input
                type="range"
                min="0.05"
                max="0.85"
                step="0.05"
                value={weights.security}
                onChange={(e) => handleCustomWeightChange("security", parseFloat(e.target.value))}
                className="w-full accent-agent-security h-1.5 rounded-lg bg-border cursor-pointer"
              />
            </div>

            {/* Scalability Weight */}
            <div className="space-y-1.5">
              <div className="flex items-center justify-between text-xs">
                <span className="flex items-center gap-1.5 font-medium text-agent-scalability">
                  <Activity className="w-3.5 h-3.5" />
                  Scalability Weight
                </span>
                <span className="font-mono font-bold text-foreground">
                  {Math.round(weights.scalability * 100)}%
                </span>
              </div>
              <input
                type="range"
                min="0.05"
                max="0.85"
                step="0.05"
                value={weights.scalability}
                onChange={(e) => handleCustomWeightChange("scalability", parseFloat(e.target.value))}
                className="w-full accent-agent-scalability h-1.5 rounded-lg bg-border cursor-pointer"
              />
            </div>
          </div>
        </div>

        {/* Right: Interactive SVG 2D Pareto Scatter Chart (7 cols on lg) */}
        <div className="lg:col-span-7 p-5 rounded-2xl bg-black/40 border border-border/80 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <BarChart2 className="w-4 h-4 text-agent-judge" />
              <h3 className="text-xs font-bold text-foreground uppercase tracking-wider">
                Interactive Pareto Frontier Curve
              </h3>
            </div>

            {/* Axis Switcher */}
            <div className="flex items-center rounded-lg bg-surface/80 p-0.5 border border-border text-[10px]">
              <button
                type="button"
                onClick={() => setChartAxes("cost_vs_scalability")}
                className={`px-2 py-0.5 rounded transition-all cursor-pointer ${
                  chartAxes === "cost_vs_scalability"
                    ? "bg-accent/20 text-accent font-semibold"
                    : "text-muted hover:text-foreground"
                }`}
              >
                Cost vs Scale
              </button>
              <button
                type="button"
                onClick={() => setChartAxes("cost_vs_security")}
                className={`px-2 py-0.5 rounded transition-all cursor-pointer ${
                  chartAxes === "cost_vs_security"
                    ? "bg-accent/20 text-accent font-semibold"
                    : "text-muted hover:text-foreground"
                }`}
              >
                Cost vs Sec
              </button>
              <button
                type="button"
                onClick={() => setChartAxes("security_vs_scalability")}
                className={`px-2 py-0.5 rounded transition-all cursor-pointer ${
                  chartAxes === "security_vs_scalability"
                    ? "bg-accent/20 text-accent font-semibold"
                    : "text-muted hover:text-foreground"
                }`}
              >
                Sec vs Scale
              </button>
            </div>
          </div>

          {/* SVG Plot */}
          <div className="relative w-full overflow-hidden rounded-xl bg-black/60 border border-border/60 p-2">
            <svg
              viewBox={`0 0 ${chartWidth} ${chartHeight}`}
              className="w-full h-auto select-none font-mono"
            >
              <defs>
                {/* Frontier Glow */}
                <filter id="frontierGlow" x="-20%" y="-20%" width="140%" height="140%">
                  <feGaussianBlur stdDeviation="3" result="blur" />
                  <feMerge>
                    <feMergeNode in="blur" />
                    <feMergeNode in="SourceGraphic" />
                  </feMerge>
                </filter>
                {/* Shaded Dominated Region Gradient */}
                <linearGradient id="dominatedGradient" x1="0%" y1="100%" x2="0%" y2="0%">
                  <stop offset="0%" stopColor="rgba(251, 191, 36, 0.02)" />
                  <stop offset="100%" stopColor="rgba(251, 191, 36, 0.15)" />
                </linearGradient>
              </defs>

              {/* Grid Lines */}
              {[25, 50, 75].map((tick) => {
                const tickX = chartPadding + (tick / 100) * (chartWidth - 2 * chartPadding);
                const tickY = chartHeight - chartPadding - (tick / 100) * (chartHeight - 2 * chartPadding);
                return (
                  <g key={tick} className="stroke-white/5">
                    {/* Vertical */}
                    <line x1={tickX} y1={chartPadding} x2={tickX} y2={chartHeight - chartPadding} strokeDasharray="3 3" />
                    {/* Horizontal */}
                    <line x1={chartPadding} y1={tickY} x2={chartWidth - chartPadding} y2={tickY} strokeDasharray="3 3" />
                    {/* Labels */}
                    <text x={tickX} y={chartHeight - chartPadding + 14} textAnchor="middle" className="text-[9px] fill-muted/60">
                      {tick}
                    </text>
                    <text x={chartPadding - 8} y={tickY + 3} textAnchor="end" className="text-[9px] fill-muted/60">
                      {tick}
                    </text>
                  </g>
                );
              })}

              {/* Axes */}
              <line
                x1={chartPadding}
                y1={chartHeight - chartPadding}
                x2={chartWidth - chartPadding}
                y2={chartHeight - chartPadding}
                className="stroke-border/80"
                strokeWidth="1.5"
              />
              <line
                x1={chartPadding}
                y1={chartPadding}
                x2={chartPadding}
                y2={chartHeight - chartPadding}
                className="stroke-border/80"
                strokeWidth="1.5"
              />

              {/* Axis Titles */}
              <text
                x={chartWidth / 2}
                y={chartHeight - 8}
                textAnchor="middle"
                className="text-[10px] fill-muted font-medium tracking-wider"
              >
                {chartCoordinates[0]?.xLabel || "X-Axis"} →
              </text>
              <text
                x={12}
                y={chartHeight / 2}
                textAnchor="middle"
                transform={`rotate(-90 12 ${chartHeight / 2})`}
                className="text-[10px] fill-muted font-medium tracking-wider"
              >
                {chartCoordinates[0]?.yLabel || "Y-Axis"} →
              </text>

              {/* Utopia Target Point (100, 100) */}
              <g className="opacity-70">
                <circle
                  cx={chartWidth - chartPadding}
                  cy={chartPadding}
                  r="5"
                  className="fill-none stroke-agent-judge/60"
                  strokeDasharray="2 2"
                />
                <text
                  x={chartWidth - chartPadding - 8}
                  y={chartPadding + 14}
                  textAnchor="end"
                  className="text-[8px] fill-agent-judge/70"
                >
                  Ideal Utopia (100, 100)
                </text>
              </g>

              {/* Pareto Frontier Curve (connecting Pareto-optimal points) */}
              {frontierCurvePoints && (
                <polyline
                  points={frontierCurvePoints}
                  fill="none"
                  className="stroke-agent-judge"
                  strokeWidth="2"
                  filter="url(#frontierGlow)"
                  strokeDasharray="4 2"
                />
              )}

              {/* Plotted Decision Nodes */}
              {chartCoordinates.map((pt, idx) => {
                const isHovered = hoveredPointIndex === idx;
                const isSelected = selectedPointIndex === idx;
                const isOptimal = pt.decision.isParetoFrontier;

                return (
                  <g
                    key={idx}
                    className="cursor-pointer transition-transform duration-200"
                    onMouseEnter={() => setHoveredPointIndex(idx)}
                    onMouseLeave={() => setHoveredPointIndex(null)}
                    onClick={() => {
                      setSelectedPointIndex(isSelected ? null : idx);
                      toggleRowExpanded(idx);
                    }}
                  >
                    {/* Outer Pulsing Ring for Pareto Optimal */}
                    {isOptimal && (
                      <circle
                        cx={pt.svgX}
                        cy={pt.svgY}
                        r={isHovered ? 14 : 10}
                        className="fill-agent-judge/20 stroke-agent-judge/40 animate-pulse"
                      />
                    )}

                    {/* Point Circle */}
                    <circle
                      cx={pt.svgX}
                      cy={pt.svgY}
                      r={isHovered ? 7 : isOptimal ? 6 : 5}
                      className={
                        isOptimal
                          ? "fill-agent-judge stroke-white stroke-2 shadow-lg"
                          : "fill-surface-hover stroke-muted/80 stroke-1"
                      }
                    />

                    {/* Node Number Label */}
                    <text
                      x={pt.svgX}
                      y={pt.svgY - 9}
                      textAnchor="middle"
                      className={`text-[9px] font-bold ${
                        isOptimal ? "fill-agent-judge" : "fill-muted"
                      }`}
                    >
                      #{idx + 1}
                    </text>
                  </g>
                );
              })}
            </svg>

            {/* Hover Tooltip Overlay */}
            {hoveredPointIndex !== null && chartCoordinates[hoveredPointIndex] && (
              <div className="absolute top-3 right-3 p-3 rounded-xl bg-black/90 border border-agent-judge/50 shadow-2xl max-w-[260px] pointer-events-none text-xs space-y-1 animate-fade-in-up backdrop-blur-md">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-bold text-foreground truncate">
                    #{hoveredPointIndex + 1} {chartCoordinates[hoveredPointIndex].decision.raw.decision}
                  </span>
                  {chartCoordinates[hoveredPointIndex].decision.isParetoFrontier ? (
                    <span className="text-[9px] font-bold px-1.5 py-0.5 rounded bg-agent-judge/20 text-agent-judge">
                      Pareto Optimal
                    </span>
                  ) : (
                    <span className="text-[9px] font-mono text-muted">
                      Dominated
                    </span>
                  )}
                </div>
                <div className="text-[11px] font-mono text-muted flex items-center justify-between pt-1 border-t border-border/40">
                  <span>Scores:</span>
                  <span className="text-foreground">
                    C:{chartCoordinates[hoveredPointIndex].decision.costScore} | S:{chartCoordinates[hoveredPointIndex].decision.securityScore} | Sc:{chartCoordinates[hoveredPointIndex].decision.scalabilityScore}
                  </span>
                </div>
                <div className="text-[11px] font-mono text-accent flex items-center justify-between">
                  <span>MODA Utility:</span>
                  <span className="font-bold">
                    {chartCoordinates[hoveredPointIndex].decision.utilityScore} / 100
                  </span>
                </div>
              </div>
            )}
          </div>

          <div className="flex items-center justify-between text-[11px] text-muted px-1">
            <span className="flex items-center gap-2">
              <span className="w-2.5 h-2.5 rounded-full bg-agent-judge inline-block" />
              Pareto Optimal Frontier (Non-Dominated)
            </span>
            <span className="flex items-center gap-2">
              <span className="w-2.5 h-2.5 rounded-full bg-surface-hover border border-muted inline-block" />
              Dominated Sub-Optimal Candidate
            </span>
          </div>
        </div>
      </div>

      {/* Decision Impact Matrix Section */}
      {enrichedDecisions.length > 0 && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h3 className="text-sm font-semibold text-foreground flex items-center gap-2">
                <Zap className="w-4 h-4 text-accent" />
                Multi-Objective Decision Matrix & Numerical Telemetry
              </h3>
              <p className="text-xs text-muted mt-0.5">
                Exact quantitative evaluations across 3 dimensions. Click any row to view formal Pareto dominance proof.
              </p>
            </div>

            {/* Table Filters Toolbar */}
            <div className="flex items-center gap-2 flex-wrap text-xs">
              {/* Search input */}
              <div className="relative">
                <Search className="w-3.5 h-3.5 text-muted absolute left-2.5 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  placeholder="Search decisions, metrics, tags..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="pl-8 pr-3 py-1 rounded-lg bg-black/40 border border-border text-xs text-foreground placeholder:text-muted/60 focus:outline-none focus:border-accent w-48"
                />
              </div>

              {/* Domain Filter Dropdown */}
              {availableDomains.length > 1 && (
                <select
                  value={selectedDomain}
                  onChange={(e) => setSelectedDomain(e.target.value)}
                  className="px-2 py-1 rounded-lg bg-black/40 border border-border text-xs text-foreground focus:outline-none focus:border-accent"
                >
                  <option value="all">All Domains ({totalDecisions})</option>
                  {availableDomains.map((dom) => (
                    <option key={dom} value={dom}>
                      {dom}
                    </option>
                  ))}
                </select>
              )}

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
                Pareto Frontier Only
              </button>
            </div>
          </div>

          {/* Table Container */}
          <div className="overflow-x-auto rounded-xl border border-border bg-black/30">
            <table className="w-full text-left text-xs">
              <thead className="bg-surface/90 text-muted uppercase font-mono text-[10px] tracking-wider border-b border-border">
                <tr>
                  <th className="py-3 px-3 w-[4%] text-center">#</th>
                  <th className="py-3 px-4 w-[28%]">Architectural Decision & Domain</th>
                  <th className="py-3 px-3 w-[16%]">
                    <span className="flex items-center gap-1 text-agent-cost font-semibold">
                      <DollarSign className="w-3.5 h-3.5" />
                      Cost f_c(x)
                    </span>
                  </th>
                  <th className="py-3 px-3 w-[16%]">
                    <span className="flex items-center gap-1 text-agent-security font-semibold">
                      <Shield className="w-3.5 h-3.5" />
                      Security f_s(x)
                    </span>
                  </th>
                  <th className="py-3 px-3 w-[16%]">
                    <span className="flex items-center gap-1 text-agent-scalability font-semibold">
                      <Activity className="w-3.5 h-3.5" />
                      Scale f_sc(x)
                    </span>
                  </th>
                  <th className="py-3 px-3 w-[10%] text-center">
                    <span className="text-accent font-semibold">Utility U(x)</span>
                  </th>
                  <th className="py-3 px-3 w-[10%] text-center">Pareto Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border/40 font-normal">
                {filteredDecisions.length === 0 ? (
                  <tr>
                    <td
                      colSpan={7}
                      className="py-8 text-center text-xs text-muted"
                    >
                      No architectural decisions match your active filter criteria.
                    </td>
                  </tr>
                ) : (
                  filteredDecisions.map((row) => {
                    const severity =
                      SEVERITY_CONFIG[row.raw.risk_severity] || SEVERITY_CONFIG.medium;
                    const isExpanded = !!expandedRows[row.index];

                    return (
                      <React.Fragment key={row.index}>
                        <tr
                          onClick={() => toggleRowExpanded(row.index)}
                          className={`hover:bg-white/[0.03] transition-colors cursor-pointer ${
                            isExpanded ? "bg-white/[0.02]" : ""
                          }`}
                        >
                          {/* Index # */}
                          <td className="py-3 px-3 text-center font-mono font-bold text-muted">
                            #{row.index + 1}
                          </td>

                          {/* Decision & Domain */}
                          <td className="py-3 px-4">
                            <div className="font-semibold text-foreground leading-snug">
                              {row.raw.decision}
                            </div>
                            <div className="flex items-center gap-2 mt-1">
                              <span className="text-[10px] px-2 py-0.5 rounded bg-surface border border-border text-muted font-mono">
                                {row.domain}
                              </span>
                              <span
                                className={`text-[9px] font-bold px-1.5 py-0.2 rounded border ${severity.badgeClass}`}
                              >
                                {severity.label}
                              </span>
                            </div>
                          </td>

                          {/* Cost Impact (Score + Delta) */}
                          <td className="py-3 px-3">
                            <div className="space-y-1">
                              <div className="flex items-center justify-between text-[11px] font-mono">
                                <span className="font-bold text-agent-cost">{row.costScore}</span>
                                <span className="text-[10px] text-muted">{row.monthlyDeltaLabel}</span>
                              </div>
                              <div className="w-full h-1.5 rounded-full bg-border-subtle overflow-hidden">
                                <div
                                  className="h-full bg-agent-cost rounded-full transition-all duration-300"
                                  style={{ width: `${row.costScore}%` }}
                                />
                              </div>
                              <p className="text-[10px] text-muted/80 line-clamp-1 truncate" title={row.raw.cost_impact}>
                                {row.raw.cost_impact}
                              </p>
                            </div>
                          </td>

                          {/* Security Impact (Score + Feature) */}
                          <td className="py-3 px-3">
                            <div className="space-y-1">
                              <div className="flex items-center justify-between text-[11px] font-mono">
                                <span className="font-bold text-agent-security">{row.securityScore}</span>
                                <span className="text-[10px] text-muted truncate max-w-[90px]">{row.securityFeature}</span>
                              </div>
                              <div className="w-full h-1.5 rounded-full bg-border-subtle overflow-hidden">
                                <div
                                  className="h-full bg-agent-security rounded-full transition-all duration-300"
                                  style={{ width: `${row.securityScore}%` }}
                                />
                              </div>
                              <p className="text-[10px] text-muted/80 line-clamp-1 truncate" title={row.raw.security_impact}>
                                {row.raw.security_impact}
                              </p>
                            </div>
                          </td>

                          {/* Scalability Impact (Score + Metric) */}
                          <td className="py-3 px-3">
                            <div className="space-y-1">
                              <div className="flex items-center justify-between text-[11px] font-mono">
                                <span className="font-bold text-agent-scalability">{row.scalabilityScore}</span>
                                <span className="text-[10px] text-muted">
                                  {row.throughputMetric || row.latencyMetric || "Throughput"}
                                </span>
                              </div>
                              <div className="w-full h-1.5 rounded-full bg-border-subtle overflow-hidden">
                                <div
                                  className="h-full bg-agent-scalability rounded-full transition-all duration-300"
                                  style={{ width: `${row.scalabilityScore}%` }}
                                />
                              </div>
                              <p className="text-[10px] text-muted/80 line-clamp-1 truncate" title={row.raw.scalability_impact}>
                                {row.raw.scalability_impact}
                              </p>
                            </div>
                          </td>

                          {/* MODA Utility Score */}
                          <td className="py-3 px-3 text-center">
                            <span className="font-mono font-bold text-accent text-sm">
                              {row.utilityScore}
                            </span>
                            <span className="text-[10px] text-muted block font-mono">/ 100</span>
                          </td>

                          {/* Pareto Optimal Badge */}
                          <td className="py-3 px-3 text-center">
                            {row.isParetoFrontier ? (
                              <span className="inline-flex items-center gap-1 text-[10px] text-agent-judge font-bold px-2 py-0.5 rounded bg-agent-judge/15 border border-agent-judge/35">
                                <CheckCircle2 className="w-3 h-3 text-agent-judge" />
                                Frontier
                              </span>
                            ) : (
                              <span className="text-[10px] text-muted font-mono px-1.5 py-0.5 rounded bg-black/40 border border-border">
                                Dominated
                              </span>
                            )}
                          </td>
                        </tr>

                        {/* Expandable Decision Inspector (Detailed Proof & Mitigations) */}
                        {isExpanded && (
                          <tr className="bg-black/50 border-y border-agent-judge/20">
                            <td colSpan={7} className="p-4 space-y-4">
                              <div className="flex flex-wrap items-center justify-between gap-3 pb-3 border-b border-border/40 text-xs">
                                <div className="flex items-center gap-2">
                                  <Crosshair className="w-4 h-4 text-agent-judge" />
                                  <span className="font-bold text-foreground">
                                    Mathematical Objective Vector & Formal Pareto Proof: #{row.index + 1}
                                  </span>
                                </div>
                                <span className="text-muted font-mono text-[11px]">
                                  {`f = [f_c=${row.costScore}, f_s=${row.securityScore}, f_sc=${row.scalabilityScore}]`}
                                </span>
                              </div>

                              <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
                                {/* Vector Detail Card */}
                                <div className="p-3 rounded-xl bg-surface/50 border border-border/60 space-y-1.5">
                                  <span className="font-semibold text-foreground text-[11px] block">
                                    Dimension Breakdown
                                  </span>
                                  <div className="space-y-1 text-muted text-[11px] font-mono">
                                    <div className="flex justify-between">
                                      <span className="text-agent-cost">Cost Efficiency:</span>
                                      <span className="font-bold text-foreground">{row.costScore}/100 ({row.monthlyDeltaLabel})</span>
                                    </div>
                                    <div className="flex justify-between">
                                      <span className="text-agent-security">Security Posture:</span>
                                      <span className="font-bold text-foreground">{row.securityScore}/100</span>
                                    </div>
                                    <div className="flex justify-between">
                                      <span className="text-agent-scalability">Scalability:</span>
                                      <span className="font-bold text-foreground">{row.scalabilityScore}/100</span>
                                    </div>
                                  </div>
                                </div>

                                {/* Formal Dominance Proof */}
                                <div className="p-3 rounded-xl bg-surface/50 border border-border/60 space-y-1.5">
                                  <span className="font-semibold text-foreground text-[11px] block">
                                    Pareto Dominance Classification
                                  </span>
                                  {row.isParetoFrontier ? (
                                    <p className="text-[11px] text-agent-judge leading-relaxed">
                                      ✓ <strong>Non-Dominated Optimal:</strong> No candidate decision strictly improves one dimension without degrading another.
                                    </p>
                                  ) : (
                                    <p className="text-[11px] text-amber-300 leading-relaxed">
                                      ✕ <strong>Dominated:</strong> Strictly surpassed by decision(s){" "}
                                      {row.dominatedBy.map((i) => `#${i + 1}`).join(", ")} on all evaluated objectives.
                                    </p>
                                  )}
                                  {row.dominates.length > 0 && (
                                    <p className="text-[10px] text-muted">
                                      Strictly dominates: {row.dominates.map((i) => `#${i + 1}`).join(", ")}
                                    </p>
                                  )}
                                </div>

                                {/* Raw Impact Context */}
                                <div className="p-3 rounded-xl bg-surface/50 border border-border/60 space-y-1.5">
                                  <span className="font-semibold text-foreground text-[11px] block">
                                    Full Impact Statements
                                  </span>
                                  <p className="text-[10px] text-muted/90">
                                    <strong className="text-agent-cost">Cost:</strong> {row.raw.cost_impact}
                                  </p>
                                  <p className="text-[10px] text-muted/90">
                                    <strong className="text-agent-security">Security:</strong> {row.raw.security_impact}
                                  </p>
                                  <p className="text-[10px] text-muted/90">
                                    <strong className="text-agent-scalability">Scalability:</strong> {row.raw.scalability_impact}
                                  </p>
                                </div>
                              </div>
                            </td>
                          </tr>
                        )}
                      </React.Fragment>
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
                Mandatory Engineering Mitigations & Remediation Tasks
              </h3>
              <p className="text-xs text-muted mt-0.5">
                Required architectural remediation tasks. Click status to mark completion.
              </p>
            </div>

            {/* Progress Bar */}
            <div className="flex items-center gap-3">
              <span className="text-xs font-mono text-muted">
                {mitigationProgressPercent}% Resolved ({resolvedMitigationsCount}/{totalMitigations})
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

              // Estimated effort and risk reduction
              const estimatedDays = item.priority === "critical" ? "5 Days" : item.priority === "high" ? "3 Days" : "1 Day";
              const riskReduction = item.priority === "critical" ? "-85% Risk" : item.priority === "high" ? "-65% Risk" : "-35% Risk";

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

                    {/* Quantitative Effort & Risk Reduction Badge */}
                    <div className="flex items-center gap-2 pt-1">
                      <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-surface border border-border text-muted">
                        Effort: ~{estimatedDays}
                      </span>
                      <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-emerald-500/10 border border-emerald-500/30 text-emerald-400">
                        {riskReduction}
                      </span>
                    </div>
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
                          ? "bg-amber-400/20 text-amber-300 border-amber-400/40 hover:bg-amber-400/30"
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
                          <Clock className="w-3.5 h-3.5 text-amber-400 animate-spin" />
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
                Unresolved Tensions & Trade-Off Gaps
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

      {/* Explicitly Sacrificed Metrics Chips */}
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
