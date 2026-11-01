/**
 * components/InputPanel.tsx
 *
 * System Architecture input interface supporting:
 *   - Plain-text description mode
 *   - Mermaid.js declarative diagram mode
 *   - Auto-detection hint for Mermaid syntax
 *   - Preloaded architectural presets
 */

"use client";

import { useMemo } from "react";
import { Code2, FileText, Sparkles, Layers } from "lucide-react";
import type { InputFormat } from "@/types/debate";

interface InputPanelProps {
  value: string;
  onChange: (val: string) => void;
  format: InputFormat;
  onFormatChange: (fmt: InputFormat) => void;
  disabled?: boolean;
}

export interface ExampleArchitecture {
  id: string;
  name: string;
  badge: string;
  format: InputFormat;
  content: string;
}

export const EXAMPLE_ARCHITECTURES: ExampleArchitecture[] = [
  {
    id: "ecommerce-mermaid",
    name: "E-Commerce Microservices",
    badge: "Mermaid",
    format: "mermaid",
    content: `graph TD
    Client[Web & Mobile Clients] --> Cloudflare[Cloudflare CDN & WAF]
    Cloudflare --> APIGw[Kong API Gateway]
    APIGw --> AuthSvc[Auth Service - Go]
    APIGw --> OrderSvc[Order Service - Node.js]
    APIGw --> ProductSvc[Product Catalog - Python]
    OrderSvc --> OrderDB[(PostgreSQL Primary)]
    ProductSvc --> ProductDB[(MongoDB ReplicaSet)]
    ProductSvc --> Cache[(Redis Cluster)]
    OrderSvc --> Kafka{Kafka Event Bus}
    Kafka --> NotifSvc[Notification Service]
    Kafka --> Analytics[ClickHouse Warehouse]`,
  },
  {
    id: "serverless-pipeline",
    name: "Serverless Event Stream",
    badge: "Text",
    format: "text",
    content: `An event-driven ingestion pipeline handling 50k events/sec. API Gateway ingests events and forwards directly to an AWS Kinesis data stream. AWS Lambda functions consume micro-batches from Kinesis and write raw JSON events into an S3 data lake. A second Lambda validates and transforms events, persisting state to DynamoDB with on-demand auto-scaling capacity. CloudWatch triggers SNS alerts on Dead Letter Queue (DLQ) spikes. Multi-region failover is coordinated via Route 53 latency routing.`,
  },
  {
    id: "fintech-payment",
    name: "FinTech Core Ledger",
    badge: "Mermaid",
    format: "mermaid",
    content: `graph LR
    User[Mobile App Client] --> Envoy[Envoy Edge Proxy with Mutual TLS]
    Envoy --> PayService[Payment Processing Engine]
    PayService --> LedgerDB[(CockroachDB Multi-Region)]
    PayService --> HSM[Cloud Hardware Security Module]
    PayService --> FraudQueue[RabbitMQ Priority Queue]
    FraudQueue --> FraudML[Real-time Fraud ML Model]`,
  },
];

export default function InputPanel({
  value,
  onChange,
  format,
  onFormatChange,
  disabled = false,
}: InputPanelProps) {
  // Detect if user typed Mermaid keywords while in text mode
  const seemsLikeMermaid = useMemo(() => {
    if (format === "mermaid" || !value) return false;
    const trimmed = value.trim();
    return (
      trimmed.startsWith("graph ") ||
      trimmed.startsWith("flowchart ") ||
      trimmed.startsWith("sequenceDiagram") ||
      trimmed.includes("-->") ||
      trimmed.includes("---")
    );
  }, [value, format]);

  return (
    <div className="glass-card p-6 flex flex-col gap-4">
      {/* Top Bar: Tabs & Preset selector */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        {/* Mode Toggle Tabs */}
        <div className="flex items-center rounded-xl bg-border-subtle p-1 border border-border">
          <button
            type="button"
            onClick={() => onFormatChange("text")}
            disabled={disabled}
            className={`
              flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-medium transition-all
              ${
                format === "text"
                  ? "bg-accent/20 text-accent border border-accent/30 shadow-sm"
                  : "text-muted hover:text-foreground hover:bg-white/5"
              }
              ${disabled ? "opacity-50 cursor-not-allowed" : "cursor-pointer"}
            `}
          >
            <FileText className="w-3.5 h-3.5" />
            Plain Text
          </button>
          <button
            type="button"
            onClick={() => onFormatChange("mermaid")}
            disabled={disabled}
            className={`
              flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-medium transition-all
              ${
                format === "mermaid"
                  ? "bg-accent/20 text-accent border border-accent/30 shadow-sm"
                  : "text-muted hover:text-foreground hover:bg-white/5"
              }
              ${disabled ? "opacity-50 cursor-not-allowed" : "cursor-pointer"}
            `}
          >
            <Code2 className="w-3.5 h-3.5" />
            Mermaid.js Diagram
          </button>
        </div>

        {/* Presets Pills */}
        <div className="flex items-center gap-1.5 flex-wrap">
          <span className="text-xs text-muted flex items-center gap-1 mr-1">
            <Sparkles className="w-3 h-3 text-accent" />
            Presets:
          </span>
          {EXAMPLE_ARCHITECTURES.map((example) => (
            <button
              key={example.id}
              type="button"
              disabled={disabled}
              onClick={() => {
                onFormatChange(example.format);
                onChange(example.content);
              }}
              className="px-2.5 py-1 rounded-md text-[11px] font-medium bg-surface-hover border border-border text-foreground hover:border-accent/40 hover:text-accent transition-all disabled:opacity-50"
            >
              {example.name}
            </button>
          ))}
        </div>
      </div>

      {/* Auto-detect notification pill */}
      {seemsLikeMermaid && (
        <div className="flex items-center justify-between px-3 py-2 rounded-lg bg-accent/10 border border-accent/25 text-xs text-foreground">
          <span className="flex items-center gap-1.5">
            <Layers className="w-3.5 h-3.5 text-accent" />
            Mermaid diagram syntax detected. Switch to Mermaid mode?
          </span>
          <button
            type="button"
            onClick={() => onFormatChange("mermaid")}
            className="text-xs font-semibold text-accent underline hover:text-accent/80 ml-2"
          >
            Switch to Mermaid
          </button>
        </div>
      )}

      {/* Input Area */}
      <div className="relative">
        <textarea
          id="architecture-input"
          disabled={disabled}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          rows={11}
          placeholder={
            format === "mermaid"
              ? "graph TD\n  Client[Browser/App] --> APIGw[API Gateway]\n  APIGw --> AuthSvc[Auth Service]\n  APIGw --> CoreSvc[Core Service]\n  CoreSvc --> DB[(Primary Database)]"
              : "Describe your system architecture, components, data flows, databases, caching layers, and external dependencies in plain English..."
          }
          className={`
            w-full rounded-xl bg-black/40 border border-border p-4 text-sm text-foreground
            placeholder:text-muted/60 focus:outline-none focus:border-accent focus:ring-1 focus:ring-accent
            transition-all resize-y
            ${format === "mermaid" ? "font-mono text-xs leading-relaxed" : "leading-relaxed"}
            ${disabled ? "opacity-60 cursor-not-allowed" : ""}
          `}
        />
      </div>

      {/* Footer Info */}
      <div className="flex items-center justify-between text-xs text-muted">
        <span>
          {format === "mermaid"
            ? "Supports flowchart / graph TD, LR, RL declarative diagrams"
            : "Natural language system design description"}
        </span>
        <span className="font-mono">{value.length} characters</span>
      </div>
    </div>
  );
}
