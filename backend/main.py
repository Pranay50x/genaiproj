"""
Multi-Agent Consensus & Argumentation Engine
FastAPI Application Entrypoint
"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from dotenv import load_dotenv

# Load .env variables before any other imports
load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers.debate import router as debate_router
from routers.parsing import router as parsing_router
from routers.retrieval import router as retrieval_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan: startup and shutdown events."""
    # Startup
    print("🚀 MACE Backend starting up...")
    print("📦 Phase 12: Visualization & Polish active.")
    yield
    # Shutdown
    print("🛑 MACE Backend shutting down...")


app = FastAPI(
    title="Multi-Agent Consensus & Argumentation Engine",
    description=(
        "An adversarial AI system for autonomous system-design analysis. "
        "Agents debate architecture trade-offs; a Pareto Judge synthesizes the result."
    ),
    version="1.0.0",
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
app.include_router(retrieval_router)
app.include_router(parsing_router)
app.include_router(debate_router)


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
        "version": "1.0.0",
        "phase": 12,
        "phase_name": "Visualization & Polish",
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
