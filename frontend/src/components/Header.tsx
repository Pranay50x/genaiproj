/**
 * components/Header.tsx
 *
 * App branding header with glowing accent and status indicator.
 */

"use client";

import { Activity, Zap } from "lucide-react";

interface HeaderProps {
  isRunning: boolean;
}

export default function Header({ isRunning }: HeaderProps) {
  return (
    <header className="glass-card-sm px-6 py-4 flex items-center justify-between">
      {/* Brand */}
      <div className="flex items-center gap-3">
        <div className="relative flex items-center justify-center w-10 h-10 rounded-xl bg-accent/10 border border-accent/20">
          <Zap className="w-5 h-5 text-accent" />
          {isRunning && (
            <span className="absolute -top-1 -right-1 w-3 h-3 rounded-full bg-agent-cost animate-ping" />
          )}
        </div>
        <div>
          <h1 className="text-lg font-semibold tracking-tight text-foreground">
            MACE
          </h1>
          <p className="text-xs text-muted leading-none">
            Multi-Agent Consensus Engine
          </p>
        </div>
      </div>

      {/* Status */}
      <div className="flex items-center gap-2 text-sm text-muted">
        <Activity className="w-4 h-4" />
        <span>
          {isRunning ? (
            <span className="text-agent-cost font-medium">● Debate Running</span>
          ) : (
            "Ready"
          )}
        </span>
      </div>
    </header>
  );
}
