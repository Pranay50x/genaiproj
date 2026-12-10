/**
 * components/Header.tsx
 *
 * App branding header with glowing accent and status indicator.
 */

"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Activity, BarChart3, Zap } from "lucide-react";

interface HeaderProps {
  isRunning: boolean;
}

export default function Header({ isRunning }: HeaderProps) {
  const pathname = usePathname();
  const isMetrics = pathname === "/metrics";

  return (
    <header className="glass-card-sm px-4 py-3 md:px-8">
      <div className="mx-auto flex max-w-[1440px] items-center justify-between gap-4">
        <div className="flex items-center gap-6">
          <Link href="/" className="flex items-center gap-3">
            <div className="relative flex size-8 items-center justify-center rounded-md bg-accent text-background">
              <Zap className="size-4 fill-current" />
              {isRunning && <span className="absolute -right-1 -top-1 size-2 rounded-full bg-agent-cost ring-2 ring-background" />}
            </div>
            <div className="flex items-baseline gap-2">
              <h1 className="text-sm font-bold tracking-[0.18em] text-foreground">MACE</h1>
              <span className="hidden text-xs text-muted sm:inline">Multi-Agent Consensus Engine</span>
            </div>
          </Link>

          <nav aria-label="Primary navigation" className="flex items-center gap-1.5 text-xs">
            <Link
              href="/"
              className={`rounded-md px-2.5 py-1.5 font-medium transition-colors ${
                !isMetrics
                  ? "bg-surface text-foreground border border-border"
                  : "text-muted hover:text-foreground"
              }`}
            >
              Workspace
            </Link>
            <Link
              href="/metrics"
              className={`inline-flex items-center gap-1.5 rounded-md px-2.5 py-1.5 font-medium transition-colors ${
                isMetrics
                  ? "bg-surface text-accent border border-accent/40"
                  : "text-muted hover:text-foreground"
              }`}
            >
              <BarChart3 className="size-3.5" />
              Metrics
            </Link>
          </nav>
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
