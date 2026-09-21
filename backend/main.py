"""
Multi-Agent Consensus & Argumentation Engine
FastAPI Application Entrypoint
"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan: startup and shutdown events."""
    # Startup
    print("🚀 MACE Backend starting up...")
    print("📦 Phase 1: Scaffolding complete — awaiting Phase 2 schema definitions.")
    yield
    # Shutdown
    print("🛑 MACE Backend shutting down...")


app = FastAPI(
    title="Multi-Agent Consensus & Argumentation Engine",
    description=(
        "An adversarial AI system for autonomous system-design analysis. "
        "Agents debate architecture trade-offs; a Pareto Judge synthesizes the result."
    ),
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ---------------------------------------------------------------------------
# CORS — allow all origins in development; tighten in production
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Routers — import and include as phases are completed
# ---------------------------------------------------------------------------
# from routers import debate, health  # (Phase 10)


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@app.get(
    "/health",
    summary="Health Check",
    tags=["System"],
    response_description="Service status and current build phase",
)
async def health_check() -> dict[str, object]:
    """
    Returns the service health status.

    Used by Docker Compose health checks and monitoring probes.
    """
    return {
        "status": "ok",
        "service": "mace-backend",
        "version": "0.1.0",
        "phase": 1,
        "phase_name": "Project Scaffolding & Environment Setup",
    }


@app.get(
    "/",
    summary="Root",
    tags=["System"],
    response_description="API welcome message",
)
async def root() -> dict[str, str]:
    """Root endpoint — redirects users to /docs for API exploration."""
    return {
        "message": "Multi-Agent Consensus & Argumentation Engine",
        "docs": "/docs",
        "health": "/health",
    }
