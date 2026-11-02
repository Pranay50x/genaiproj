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

import { useState, useMemo } from "react";
import { Code2, FileText, Sparkles, Layers, Eye, Edit3, Columns } from "lucide-react";
import type { InputFormat } from "@/types/debate";
import MermaidPreview from "@/components/MermaidPreview";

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
  mermaidContent: string;
  textContent: string;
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
    mermaidContent: `graph TD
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
    textContent: `A modern microservices e-commerce platform. Web and mobile clients route through Cloudflare CDN/WAF to a Kong API Gateway. Kong directs traffic to Auth Service (Go), Order Service (Node.js), and Product Catalog (Python). Data persistence uses PostgreSQL Primary for orders, MongoDB ReplicaSet for product catalog, and a Redis cluster for caching. Order service publishes to a Kafka event bus, which distributes events to Notification Service and a ClickHouse analytics warehouse.`,
  },
  {
    id: "serverless-pipeline",
    name: "Serverless Event Stream",
    badge: "Text",
    format: "text",
    content: `An event-driven ingestion pipeline handling 50k events/sec. API Gateway ingests events and forwards directly to an AWS Kinesis data stream. AWS Lambda functions consume micro-batches from Kinesis and write raw JSON events into an S3 data lake. A second Lambda validates and transforms events, persisting state to DynamoDB with on-demand auto-scaling capacity. CloudWatch triggers SNS alerts on Dead Letter Queue (DLQ) spikes. Multi-region failover is coordinated via Route 53 latency routing.`,
    mermaidContent: `flowchart TD
    Client[50k Events/sec Stream] --> APIGw[AWS API Gateway]
    APIGw --> Kinesis[AWS Kinesis Data Stream]
    Kinesis --> LambdaRaw[Ingestion Lambda Micro-batches]
    LambdaRaw --> S3[(AWS S3 Data Lake)]
    Kinesis --> LambdaTransform[Validation & Transform Lambda]
    LambdaTransform --> DynamoDB[(DynamoDB On-Demand)]
    LambdaTransform -.-> DLQ[CloudWatch & SNS DLQ]
    Route53[Route 53 Multi-Region] --> APIGw`,
    textContent: `An event-driven ingestion pipeline handling 50k events/sec. API Gateway ingests events and forwards directly to an AWS Kinesis data stream. AWS Lambda functions consume micro-batches from Kinesis and write raw JSON events into an S3 data lake. A second Lambda validates and transforms events, persisting state to DynamoDB with on-demand auto-scaling capacity. CloudWatch triggers SNS alerts on Dead Letter Queue (DLQ) spikes. Multi-region failover is coordinated via Route 53 latency routing.`,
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
    mermaidContent: `graph LR
    User[Mobile App Client] --> Envoy[Envoy Edge Proxy with Mutual TLS]
    Envoy --> PayService[Payment Processing Engine]
    PayService --> LedgerDB[(CockroachDB Multi-Region)]
    PayService --> HSM[Cloud Hardware Security Module]
    PayService --> FraudQueue[RabbitMQ Priority Queue]
    FraudQueue --> FraudML[Real-time Fraud ML Model]`,
    textContent: `A high-assurance FinTech core ledger architecture. Mobile app clients connect to Envoy Edge Proxy with mutual TLS. Envoy forwards requests to the Payment Processing Engine, which commits double-entry transactions to a multi-region CockroachDB cluster. Cryptographic signing is secured via Cloud Hardware Security Modules (HSM). Asynchronous fraud detection is routed through RabbitMQ priority queues to real-time ML inference workers.`,
  },
];

type MermaidViewMode = "editor" | "preview" | "split";

export default function InputPanel({
  value,
  onChange,
  format,
  onFormatChange,
  disabled = false,
}: InputPanelProps) {
  const [mermaidView, setMermaidView] = useState<MermaidViewMode>("split");

  // Handle format toggle with automatic translation for known presets
  const handleFormatChange = (newFormat: InputFormat) => {
    if (newFormat === format) return;
    onFormatChange(newFormat);

    // If current value matches a preset, seamlessly switch content to the other format
    const matchingPreset = EXAMPLE_ARCHITECTURES.find(
      (ex) =>
        ex.content === value ||
        ex.mermaidContent === value ||
        ex.textContent === value
    );

    if (matchingPreset) {
      if (newFormat === "mermaid") {
        onChange(matchingPreset.mermaidContent);
      } else {
        onChange(matchingPreset.textContent);
      }
    }
  };

  const handleSelectPreset = (example: ExampleArchitecture) => {
    if (format === "mermaid") {
      onChange(example.mermaidContent);
    } else {
      onChange(example.textContent);
    }
  };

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
    <div className="glass-card flex flex-col gap-5 p-5 md:p-6">
      <div className="flex flex-col justify-between gap-4 border-b border-border-subtle pb-5 sm:flex-row sm:items-start">
        {/* Mode Toggle Tabs */}
        <div className="flex items-center rounded-xl bg-border-subtle/80 p-1 border border-border/60 shadow-inner">
          <button
            type="button"
            onClick={() => handleFormatChange("text")}
            disabled={disabled}
            className={`
              flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-all
              ${
                format === "text"
                  ? "bg-accent/25 text-white border border-accent/40 shadow-sm"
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
            onClick={() => handleFormatChange("mermaid")}
            disabled={disabled}
            className={`
              flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-all
              ${
                format === "mermaid"
                  ? "bg-accent/25 text-white border border-accent/40 shadow-sm"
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
          <span className="text-[11px] font-medium text-muted flex items-center gap-1 mr-0.5">
            <Sparkles className="w-3 h-3 text-accent" />
            Presets:
          </span>
          {EXAMPLE_ARCHITECTURES.map((example) => (
            <button
              key={example.id}
              type="button"
              disabled={disabled}
              onClick={() => handleSelectPreset(example)}
              className="px-2.5 py-1 rounded-lg text-[11px] font-medium bg-surface-hover/80 border border-border/80 text-foreground hover:border-accent/50 hover:bg-accent/10 hover:text-accent transition-all disabled:opacity-50 cursor-pointer shadow-sm"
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
            onClick={() => handleFormatChange("mermaid")}
            className="text-xs font-semibold text-accent underline hover:text-accent/80 ml-2 cursor-pointer"
          >
            Switch to Mermaid
          </button>
        </div>
      )}

      {/* Mermaid View Mode Selector (Editor / Preview / Split) */}
      {format === "mermaid" && (
        <div className="flex items-center justify-between text-xs border-b border-border/40 pb-2">
          <span className="text-muted font-medium text-[11px]">Diagram Workspace</span>
          <div className="flex items-center rounded-lg bg-black/40 p-0.5 border border-border text-[11px]">
            <button
              type="button"
              onClick={() => setMermaidView("editor")}
              className={`flex items-center gap-1 px-2.5 py-1 rounded transition-colors cursor-pointer ${
                mermaidView === "editor"
                  ? "bg-accent/20 text-accent font-semibold"
                  : "text-muted hover:text-foreground"
              }`}
            >
              <Edit3 className="w-3 h-3" />
              Source
            </button>
            <button
              type="button"
              onClick={() => setMermaidView("preview")}
              className={`flex items-center gap-1 px-2.5 py-1 rounded transition-colors cursor-pointer ${
                mermaidView === "preview"
                  ? "bg-accent/20 text-accent font-semibold"
                  : "text-muted hover:text-foreground"
              }`}
            >
              <Eye className="w-3 h-3" />
              Preview
            </button>
            <button
              type="button"
              onClick={() => setMermaidView("split")}
              className={`flex items-center gap-1 px-2.5 py-1 rounded transition-colors cursor-pointer ${
                mermaidView === "split"
                  ? "bg-accent/20 text-accent font-semibold"
                  : "text-muted hover:text-foreground"
              }`}
            >
              <Columns className="w-3 h-3" />
              Split
            </button>
          </div>
        </div>
      )}

      {/* Input Area / Preview Area */}
      <div className="space-y-3">
        {/* Editor View */}
        {(format === "text" || mermaidView !== "preview") && (
          <div className="relative">
            <textarea
              id="architecture-input"
              disabled={disabled}
              value={value}
              onChange={(e) => onChange(e.target.value)}
              rows={format === "mermaid" && mermaidView === "split" ? 6 : 11}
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
        )}

        {/* Live Diagram Visualizer */}
        {format === "mermaid" && mermaidView !== "editor" && (
          <MermaidPreview chart={value} />
        )}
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
