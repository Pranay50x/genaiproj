/**
 * components/MermaidPreview.tsx
 *
 * Interactive, client-side Mermaid.js diagram visualizer.
 * Safely parses and renders declarative architecture diagrams in dark theme.
 */

"use client";

import { useEffect, useRef, useState } from "react";
import { AlertCircle, CheckCircle2, ZoomIn, ZoomOut, RotateCcw } from "lucide-react";

interface MermaidPreviewProps {
  chart: string;
}

const MERMAID_DIAGRAM_PREFIXES = [
  "graph",
  "flowchart",
  "sequencediagram",
  "classdiagram",
  "statediagram",
  "erdiagram",
  "gantt",
  "pie",
  "gitgraph",
  "c4context",
  "c4container",
  "c4component",
  "c4dynamic",
  "c4deployment",
  "mindmap",
  "timeline",
  "quadrantchart",
  "sankey-beta",
  "xychart-beta",
  "block-beta",
  "architecture-beta",
  "packet-beta",
  "kanban",
  "zenuml",
  "journey",
];

function isLikelyMermaidDiagram(text: string): boolean {
  const clean = text
    .split("\n")
    .map((line) => line.trim())
    .filter((line) => line && !line.startsWith("%%"))
    .join(" ")
    .toLowerCase();
  return MERMAID_DIAGRAM_PREFIXES.some((prefix) => clean.startsWith(prefix));
}

let idCounter = 0;
let isMermaidInitialized = false;

function initMermaid(mermaid: typeof import("mermaid").default) {
  if (isMermaidInitialized) return;
  mermaid.initialize({
    startOnLoad: false,
    suppressErrorRendering: true,
    theme: "dark",
    securityLevel: "loose",
    themeVariables: {
      darkMode: true,
      background: "transparent",
      mainBkg: "#12161b",
      nodeBorder: "#fbbf24",
      clusterBkg: "#0b0d10",
      clusterBorder: "rgba(251, 191, 36, 0.25)",
      lineColor: "#83b9ef",
      textColor: "#f3f4f1",
      fontFamily: "var(--font-geist-sans), system-ui, sans-serif",
      primaryColor: "#fbbf24",
      primaryTextColor: "#0b0d10",
      primaryBorderColor: "#fbbf24",
      secondaryColor: "#34d399",
      tertiaryColor: "#f87171",
    },
  });
  isMermaidInitialized = true;
}

export default function MermaidPreview({ chart }: MermaidPreviewProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [svgContent, setSvgContent] = useState<string>("");
  const [error, setError] = useState<string | null>(null);
  const [zoom, setZoom] = useState<number>(1);
  const [isRendered, setIsRendered] = useState<boolean>(false);
  const renderSeqRef = useRef<number>(0);

  useEffect(() => {
    const currentSeq = ++renderSeqRef.current;
    let isMounted = true;

    async function renderChart() {
      const trimmed = (chart || "").trim();

      if (!trimmed) {
        if (isMounted && renderSeqRef.current === currentSeq) {
          setSvgContent("");
          setError(null);
          setIsRendered(false);
        }
        return;
      }

      // Check if text starts with a valid Mermaid diagram declaration
      if (!isLikelyMermaidDiagram(trimmed)) {
        if (isMounted && renderSeqRef.current === currentSeq) {
          setError(
            "No Mermaid diagram header detected (e.g., 'graph TD', 'flowchart LR'). " +
            "If your architecture description is in English prose, switch to the 'Plain Text' tab above."
          );
          setSvgContent("");
          setIsRendered(false);
        }
        return;
      }

      const renderId = `mermaid-chart-${++idCounter}`;

      try {
        const mermaid = (await import("mermaid")).default;
        initMermaid(mermaid);

        // mermaid.render will compile the SVG and throw if syntax is invalid
        const { svg } = await mermaid.render(renderId, trimmed);

        // Only commit if this render is still the latest one and component is mounted
        if (isMounted && renderSeqRef.current === currentSeq) {
          setSvgContent(svg);
          setError(null);
          setIsRendered(true);
        }
      } catch (err: unknown) {
        // Clean up only our own specific temporary container if mermaid left it behind on error
        if (typeof document !== "undefined") {
          const tempEl = document.getElementById(`d${renderId}`);
          if (tempEl && tempEl.parentNode) {
            tempEl.parentNode.removeChild(tempEl);
          }
        }

        if (isMounted && renderSeqRef.current === currentSeq) {
          const rawMessage = err instanceof Error ? err.message : String(err);
          const firstLine = rawMessage.split("\n")[0] || "Invalid Mermaid syntax";
          const userFriendlyMessage =
            firstLine.includes("firstChild") || firstLine.includes("Cannot read properties of null")
              ? "Unable to compile diagram syntax. Please check node declarations, arrows, or brackets."
              : firstLine;

          setError(userFriendlyMessage);
          setSvgContent("");
          setIsRendered(false);
        }
      }
    }

    renderChart();

    return () => {
      isMounted = false;
    };
  }, [chart]);

  const handleZoomIn = () => setZoom((prev) => Math.min(prev + 0.15, 2.0));
  const handleZoomOut = () => setZoom((prev) => Math.max(prev - 0.15, 0.5));
  const handleResetZoom = () => setZoom(1);

  if (!chart.trim()) {
    return (
      <div className="h-48 rounded-xl border border-border/50 bg-black/30 flex items-center justify-center text-xs text-muted">
        Enter Mermaid diagram syntax to see live visualization.
      </div>
    );
  }

  return (
    <div className="relative rounded-xl border border-border/70 bg-black/40 overflow-hidden flex flex-col">
      {/* Visualizer Toolbar */}
      <div className="flex items-center justify-between px-3 py-2 bg-surface/80 border-b border-border/40 text-xs">
        <div className="flex items-center gap-2">
          {error ? (
            <span className="flex items-center gap-1.5 text-agent-security font-medium text-[11px]">
              <AlertCircle className="w-3.5 h-3.5" />
              Syntax Warning
            </span>
          ) : isRendered ? (
            <span className="flex items-center gap-1.5 text-agent-cost font-medium text-[11px]">
              <CheckCircle2 className="w-3.5 h-3.5" />
              Rendered Graph
            </span>
          ) : (
            <span className="text-muted text-[11px]">Compiling diagram...</span>
          )}
        </div>

        {isRendered && !error && (
          <div className="flex items-center gap-1">
            <button
              type="button"
              onClick={handleZoomOut}
              title="Zoom out"
              className="p-1 rounded hover:bg-white/10 text-muted hover:text-foreground transition-colors cursor-pointer"
            >
              <ZoomOut className="w-3.5 h-3.5" />
            </button>
            <span className="text-[10px] font-mono text-muted px-1">
              {Math.round(zoom * 100)}%
            </span>
            <button
              type="button"
              onClick={handleZoomIn}
              title="Zoom in"
              className="p-1 rounded hover:bg-white/10 text-muted hover:text-foreground transition-colors cursor-pointer"
            >
              <ZoomIn className="w-3.5 h-3.5" />
            </button>
            <button
              type="button"
              onClick={handleResetZoom}
              title="Reset zoom"
              className="p-1 rounded hover:bg-white/10 text-muted hover:text-foreground transition-colors cursor-pointer ml-1"
            >
              <RotateCcw className="w-3.5 h-3.5" />
            </button>
          </div>
        )}
      </div>

      {/* Render Area */}
      <div className="p-4 overflow-auto max-h-[380px] min-h-[160px] flex items-center justify-center bg-radial-gradient">
        {error ? (
          <div className="text-center p-4 max-w-md text-xs text-agent-security space-y-1">
            <p className="font-semibold">Unable to render diagram preview</p>
            <p className="text-[11px] text-muted font-mono">{error}</p>
          </div>
        ) : svgContent ? (
          <div
            ref={containerRef}
            style={{ transform: `scale(${zoom})`, transformOrigin: "center center" }}
            className="transition-transform duration-150 ease-out flex justify-center [&_svg]:max-w-full [&_svg]:h-auto"
            dangerouslySetInnerHTML={{ __html: svgContent }}
          />
        ) : (
          <div className="text-xs text-muted flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-accent animate-ping" />
            Generating SVG graph representation...
          </div>
        )}
      </div>
    </div>
  );
}
