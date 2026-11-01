/**
 * components/AgentNode.tsx
 *
 * Single agent node in the execution tracker.
 * Pulses when active, glows when completed.
 */

"use client";

import {
  CircleCheckBig,
  CircleDot,
  DollarSign,
  Gavel,
  Loader2,
  Scale,
  Shield,
} from "lucide-react";

import type { AgentRole, NodeStatus } from "@/types/debate";

interface AgentNodeProps {
  role: AgentRole;
  label: string;
  status: NodeStatus;
}

const ROLE_CONFIG: Record<
  AgentRole,
  {
    icon: React.ComponentType<{ className?: string }>;
    color: string;
    glowColor: string;
    bgColor: string;
    borderColor: string;
  }
> = {
  cost_optimist: {
    icon: DollarSign,
    color: "text-agent-cost",
    glowColor: "--agent-cost-glow",
    bgColor: "bg-agent-cost-bg",
    borderColor: "border-agent-cost/30",
  },
  security_paranoid: {
    icon: Shield,
    color: "text-agent-security",
    glowColor: "--agent-security-glow",
    bgColor: "bg-agent-security-bg",
    borderColor: "border-agent-security/30",
  },
  scalability_realist: {
    icon: Scale,
    color: "text-agent-scalability",
    glowColor: "--agent-scalability-glow",
    bgColor: "bg-agent-scalability-bg",
    borderColor: "border-agent-scalability/30",
  },
  judge: {
    icon: Gavel,
    color: "text-agent-judge",
    glowColor: "--agent-judge-glow",
    bgColor: "bg-agent-judge-bg",
    borderColor: "border-agent-judge/30",
  },
};

const STATUS_LABEL: Record<NodeStatus, string> = {
  idle: "Waiting",
  active: "Analyzing…",
  completed: "Done",
  error: "Error",
};

export default function AgentNode({ role, label, status }: AgentNodeProps) {
  const config = ROLE_CONFIG[role];
  const Icon = config.icon;
  const isActive = status === "active";
  const isCompleted = status === "completed";

  return (
    <div
      className={`
        relative flex flex-col items-center gap-2 p-4 rounded-2xl border transition-all duration-500
        ${config.bgColor} ${config.borderColor}
        ${isActive ? "node-active" : ""}
        ${isCompleted ? "ring-1 ring-inset" : ""}
      `}
      style={
        {
          "--glow-color": `var(${config.glowColor})`,
          ...(isCompleted
            ? {
                ringColor: `var(${config.glowColor})`,
                boxShadow: `0 0 12px var(${config.glowColor})`,
              }
            : {}),
        } as React.CSSProperties
      }
    >
      {/* Icon Circle */}
      <div
        className={`
          w-14 h-14 rounded-full flex items-center justify-center
          border ${config.borderColor} ${config.bgColor}
          transition-transform duration-300
          ${isActive ? "scale-110" : "scale-100"}
        `}
      >
        {isActive ? (
          <Loader2 className={`w-7 h-7 ${config.color} animate-spin`} />
        ) : (
          <Icon className={`w-7 h-7 ${config.color}`} />
        )}
      </div>

      {/* Label */}
      <span className="text-sm font-medium text-foreground text-center leading-tight">
        {label}
      </span>

      {/* Status Badge */}
      <span
        className={`
          inline-flex items-center gap-1.5 text-xs font-medium px-2.5 py-1 rounded-full
          ${status === "idle" ? "text-muted bg-border-subtle" : ""}
          ${isActive ? `${config.color} ${config.bgColor}` : ""}
          ${isCompleted ? `${config.color} ${config.bgColor}` : ""}
          ${status === "error" ? "text-agent-security bg-agent-security-bg" : ""}
        `}
      >
        {isCompleted && <CircleCheckBig className="w-3 h-3" />}
        {status === "idle" && <CircleDot className="w-3 h-3" />}
        {STATUS_LABEL[status]}
      </span>
    </div>
  );
}
