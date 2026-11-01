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
    <header className="glass-card-sm px-4 py-3 md:px-8">
      <div className="mx-auto flex max-w-[1440px] items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="relative flex size-8 items-center justify-center rounded-md bg-accent text-background">
            <Zap className="size-4 fill-current" />
            {isRunning && <span className="absolute -right-1 -top-1 size-2 rounded-full bg-agent-cost ring-2 ring-background" />}
          </div>
          <div className="flex items-baseline gap-2">
            <h1 className="text-sm font-bold tracking-[0.18em] text-foreground">MACE</h1>
            <span className="hidden text-xs text-muted sm:inline">Multi-Agent Consensus Engine</span>
          </div>
        </div>
        <div className="flex items-center gap-4 text-xs text-muted">
          <span className="hidden items-center gap-2 md:flex"><span className="size-1.5 rounded-full bg-agent-cost" /> Live workspace</span>
          <span className={isRunning ? "font-medium text-agent-cost" : "text-muted"}>
            {isRunning ? "Debate running" : "Ready to review"}
          </span>
          <Activity className="size-3.5" />
        </div>
      </div>
    </header>
  );
}
