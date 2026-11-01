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

export default function MermaidPreview({ chart }: MermaidPreviewProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [svgContent, setSvgContent] = useState<string>("");
  const [error, setError] = useState<string | null>(null);
  const [zoom, setZoom] = useState<number>(1);
  const [isRendered, setIsRendered] = useState<boolean>(false);

  useEffect(() => {
    let isMounted = true;

    async function renderChart() {
      if (!chart || !chart.trim()) {
        setSvgContent("");
        setError(null);
        setIsRendered(false);
        return;
      }

      try {
        const mermaid = (await import("mermaid")).default;
        mermaid.initialize({
          startOnLoad: false,
          theme: "dark",
          securityLevel: "loose",
          themeVariables: {
            darkMode: true,
            background: "transparent",
            mainBkg: "#0f1423",
            nodeBorder: "#7c6bff",
            clusterBkg: "#0b0f19",
            clusterBorder: "rgba(99, 120, 170, 0.3)",
            lineColor: "#60a5fa",
            textColor: "#e8ecf4",
            fontFamily: "var(--font-geist-sans), system-ui, sans-serif",
            primaryColor: "#7c6bff",
            primaryTextColor: "#ffffff",
            primaryBorderColor: "#7c6bff",
            secondaryColor: "#34d399",
            tertiaryColor: "#f87171",
          },
        });

        const id = `mermaid-svg-${Date.now()}`;
        const { svg } = await mermaid.render(id, chart);

        if (isMounted) {
          setSvgContent(svg);
          setError(null);
          setIsRendered(true);
        }
      } catch (err: unknown) {
        if (isMounted) {
          const message = err instanceof Error ? err.message : String(err);
          // Strip noisy mermaid internal stack traces
          const cleanMessage = message.split("\n")[0] || "Invalid Mermaid syntax";
          setError(cleanMessage);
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
