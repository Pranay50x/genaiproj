# CLAUDE.md — Multi-Agent Consensus & Argumentation Engine

> **For AI assistants**: Read this file at the start of every session. It contains the full project context, tech stack, phase completion status, architecture, and coding conventions. Never assume — always reference this file first.

---

## Project Overview

This is a **Multi-Agent Consensus & Argumentation Engine** for autonomous system-design analysis and remediation. It takes an architecture description (text or Mermaid.js diagram) as input and runs it through a structured debate between AI agents with opposing personas. A Judge agent synthesizes the debate into a final trade-off matrix.

### Core Concept (from `project.md`)

The system extends observability into **autonomous remediation**:

1. **Multi-Modal Data Ingestion** — Ingests metrics, logs, and tracing data; builds a time-aligned system graph.
2. **Dynamic Graph Construction** — Extracts "anomalous subgraphs" (node + 1–2 hop neighbors) to model cascading failures.
3. **GraphRAG for Root Cause Analysis** — An LLM traces the failure path, distinguishing root causes from cascading victims.
4. **Autonomous Remediation** — Injects WebAssembly (WASM) rules into the service mesh (Envoy/Istio) to create dynamic circuit breakers that isolate the fault automatically.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend API | FastAPI (Python 3.11+) |
| Agent Orchestration | LangGraph |
| LLM — Debaters | Groq API (Llama 3) |
| LLM — Judge | Google Gemini API |
| Vector DB | ChromaDB (HNSW index) |
| Embeddings | sentence-transformers |
| Diagram Parsing | mermaid-parser-py → AST → JSON |
| Frontend | Next.js + Tailwind CSS |
| Containerization | Docker + docker-compose |
| Type Checking | Pyright (strict) |
| Linting | ruff |
| CI/CD | GitHub Actions |

---

## Directory Structure

```
genaiproj/
├── CLAUDE.md                  # ← This file (AI context)
├── README.md                  # Project overview & setup
├── project.md                 # Architecture deep-dive (source of truth for design)
├── phaseplan.md               # 12-phase development roadmap
├── pyproject.toml             # Python project config (pyright + ruff)
├── docker-compose.yml         # Orchestrates backend + ChromaDB
├── .github/
│   └── workflows/
│       └── lint.yml           # CI/CD: ruff + pyright on every push/PR
└── backend/
    ├── main.py                # FastAPI app entrypoint
    ├── requirements.txt       # Python dependencies
    ├── Dockerfile             # Backend container image
    ├── .env.example           # Environment variable template
    ├── routers/               # FastAPI route handlers (one file per domain)
    │   ├── __init__.py
    │   ├── debate.py          # Phase 10: Debate execution & SSE streaming endpoints
    │   ├── parsing.py         # Phase 5: Mermaid diagram parsing endpoints
    │   └── retrieval.py       # Phase 4: ChromaDB semantic search endpoints
    ├── core/                  # Business logic, LangGraph state machines, GraphRAG
    │   ├── __init__.py
    │   ├── ingestion/         # Phase 3: Knowledge corpus ingestion pipeline
    │   │   ├── __init__.py
    │   │   ├── corpus_sources.py  # AWS WAF + system design pattern corpus
    │   │   ├── chunker.py         # Recursive character text splitter
    │   │   ├── embedder.py        # sentence-transformers embedding pipeline
    │   │   └── ingest.py          # Orchestrator (source → chunk → embed)
    │   ├── vectordb/          # Phase 4: ChromaDB client, loader, retriever
    │   │   ├── __init__.py
    │   │   ├── chroma_client.py   # ChromaDB connection & collection manager
    │   │   ├── loader.py          # Vector DB ingestion loader
    │   │   └── retriever.py       # Top-K semantic retriever
    │   ├── parsing/           # Phase 5: Declarative Diagram Parsing (Mermaid.js)
    │   │   ├── __init__.py
    │   │   ├── mermaid_parser.py  # Pure-Python Mermaid AST parser
    │   │   └── graph_compiler.py  # Compiles AST to ArchitectureGraph
    │   ├── agents/            # Phase 6, 7 & 9: Debater Personas, Groq Nodes & Gemini Judge
    │   │   ├── __init__.py
    │   │   ├── base_persona.py    # PromptBuilder & registry
    │   │   ├── cost_optimist.py   # Cost-Optimist persona config
    │   │   ├── security_paranoid.py  # Security-Paranoid persona config
    │   │   ├── scalability_realist.py # Scalability-Realist persona config
    │   │   ├── groq_client.py     # Groq API client (Llama 3) & JSON mode
    │   │   ├── gemini_client.py   # Phase 9: Google Gemini API client & mock generator
    │   │   ├── judge_persona.py   # Phase 9: Pareto optimization prompt builder
    │   │   ├── judge_node.py      # Phase 9: Judge synthesis LangGraph node functions
    │   │   └── nodes.py           # Debater & Judge LangGraph node functions
    │   └── graphs/            # Phase 7, 8 & 9: LangGraph State Machine, Routing & Judge
    │       ├── __init__.py
    │       ├── context_injection.py # ChromaDB RAG context injector & node
    │       ├── debate_graph.py    # Multi-agent debate StateGraph builder & runners
    │       └── routing.py         # Phase 8 & 9: Conditional routing, validation & Judge wiring
    └── models/                # Pydantic schemas and TypedDicts
        ├── __init__.py
        ├── input_schemas.py   # Architecture input schemas
        ├── graph_state.py     # DebateState TypedDict
        ├── agent_output.py    # Agent & Judge output schemas
        ├── retrieval.py       # Vector DB retrieval schemas
        ├── mermaid_schemas.py # Mermaid AST schemas
        ├── persona_schemas.py # Debater persona configuration schemas
        └── debate_schemas.py  # Phase 10: Debate API request/response schemas
```

---

## Agent Personas (Phase 6)

| Agent | Role | Bias |
|---|---|---|
| **Cost-Optimist** | Penalizes over-provisioning and idle compute | Minimize cost at all times |
| **Security-Paranoid** | Enforces zero-trust, encryption, least-privilege | Treat every component as compromised |
| **Scalability-Realist** | Focuses on HA, caching, throughput | System must survive 10x traffic spike |
| **Judge (Gemini)** | Pareto-optimal synthesis | No bias — output a trade-off matrix only |

---

## Phase Completion Status

| Phase | Name | Status |
|---|---|---|
| **1** | Project Scaffolding & Environment Setup | ✅ **COMPLETE** |
| **2** | Schema Definition & Data Models | ✅ **COMPLETE** |
| **3** | Knowledge Corpus Ingestion | ✅ **COMPLETE** |
| **4** | Vector Database Deployment (RAG Setup) | ✅ **COMPLETE** |
| **5** | Declarative Diagram Parsing (Mermaid.js) | ✅ **COMPLETE** |
| **6** | Debater Persona Engineering | ✅ **COMPLETE** |
| **7** | LangGraph State Machine Construction | ✅ **COMPLETE** |
| **8** | Adversarial Edge Routing & Validation | ✅ **COMPLETE** |
| **9** | The Judge Synthesis Node | ✅ **COMPLETE** |
| **10** | API Endpoint Integration | ✅ **COMPLETE** |
| **11** | Frontend Dashboard Scaffolding | ✅ **COMPLETE** |
| **12** | Visualization & Polish | ✅ **COMPLETE** |

---

## Key Files to Know

| File | Purpose |
|---|---|
| [`project.md`](./project.md) | Deep architectural explanation — the "why" behind design choices |
| [`phaseplan.md`](./phaseplan.md) | Granular task definitions for all 12 phases |
| [`backend/main.py`](./backend/main.py) | FastAPI entrypoint — add new routers here |
| [`backend/models/`](./backend/models/) | All Pydantic schemas live here — never define schemas inline in routers |
| [`backend/core/`](./backend/core/) | All LangGraph graphs, RAG pipelines, and agent logic |
| [`backend/core/ingestion/`](./backend/core/ingestion/) | Phase 3: corpus sourcing, chunking, and embedding pipeline |
| [`backend/routers/`](./backend/routers/) | HTTP route handlers only — delegate logic to `core/` |

---

## Environment Variables

Copy `backend/.env.example` to `backend/.env` and fill in:

```
GROQ_API_KEY=       # Llama 3 debater agents
GEMINI_API_KEY=     # Judge synthesis node
CHROMA_HOST=        # ChromaDB host (default: localhost; Docker: chromadb)
CHROMA_PORT=        # ChromaDB port (default: 8001; Docker internal: 8000)
ENVIRONMENT=        # development | production
```

---

## Local Development

```bash
# 1. Start all services
docker compose up --build

# 2. Backend only (no Docker)
cd backend
python -m venv .venv
source .venv/bin/activate
pip install --pre -r requirements.txt     # --pre required: Python 3.14 needs pydantic-core pre-release wheels
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# 3. Type-check
pyright backend/

# 4. Lint
ruff check backend/
```

**Health check:** `GET http://localhost:8000/health` → `{"status": "ok", "phase": 1}`

---

## Coding Conventions

1. **Type hints everywhere** — Pyright strict mode is enforced in CI.
2. **Pydantic for all I/O** — No raw `dict` in route handlers or agent outputs.
3. **No logic in routers** — Routers call `core/` functions only.
4. **One LangGraph graph per file** in `backend/core/graphs/`.
5. **Environment secrets via `.env`** — Never hardcode API keys.
6. **Ruff** for formatting + linting (replaces black + isort + flake8).
7. **Always run `ruff check` AND `ruff format --check`** before pushing — CI enforces both.

---

## CI/CD Pipeline (`.github/workflows/lint.yml`)

CI runs two jobs on every push/PR to `main` and `develop`:

### 1. Ruff Lint (`ruff check` + `ruff format --check`)

Runs against the global Python (no venv needed). Key rules to watch:

| Rule | What it catches | How to avoid |
|---|---|---|
| **I001** | Import blocks not sorted by isort | Run `ruff check --fix` before committing |
| **ANN** | Missing type annotations | Add return types to all functions |
| **format** | Code style (line length, string concat, trailing whitespace) | Run `ruff format backend/` before committing |

> **Tip:** Run `ruff check --fix backend/ && ruff format backend/` as a single pre-commit step to catch everything.

### 2. Pyright Type Check (strict mode)

**⚠️ Pyright requires a venv.** The `pyproject.toml` configures:

```toml
[tool.pyright]
venvPath = "backend"
venv = ".venv"
```

This tells Pyright to resolve imports from `backend/.venv`. The CI workflow creates this venv explicitly:

```yaml
- name: Create venv and install dependencies
  run: |
    cd backend
    python -m venv .venv
    source .venv/bin/activate
    pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
    pip install --no-cache-dir --pre -r requirements.txt
    pip install pyright

- name: Run Pyright
  run: |
    cd backend
    source .venv/bin/activate
    pyright .
```

**If you skip the venv, Pyright will emit:** `venv .venv subdirectory not found` and may fail to resolve third-party imports.

### Common Pyright Strict Mode Pitfalls

| Issue | Cause | Fix |
|---|---|---|
| `list[Unknown]` on Pydantic fields | `default_factory=list` — Pyright can't infer element type through bare `list` | Use `default_factory=lambda: list[YourType]()` |
| `dict[str, Unknown]` | Same issue with `default_factory=dict` | Use `default_factory=lambda: dict[str, YourType]()` |
| `reportUnknownVariableType` | Variable type contains `Unknown` | Add explicit type annotations |
| `reportMissingImports` | Third-party package not in venv | Ensure venv is activated and deps installed |

---

## Phase 3 Deliverables (COMPLETE)

The following files were created:
- `backend/core/ingestion/__init__.py` — Package init, exports all public APIs
- `backend/core/ingestion/corpus_sources.py` — `CorpusSource`, `CorpusDocument`, 14 AWS WAF docs (all 6 pillars), 12 system design pattern docs
- `backend/core/ingestion/chunker.py` — `RecursiveCharacterSplitter`, `TextChunk`, `ChunkMetadata` with paragraph→sentence→clause→word hierarchy
- `backend/core/ingestion/embedder.py` — `SentenceTransformerEmbedder`, `EmbeddingConfig`, `EmbeddingResult` with lazy loading and hash-based fallback
- `backend/core/ingestion/ingest.py` — `IngestionPipeline`, `IngestionResult` orchestrator (source→chunk→embed)

---

## Phase 5 Deliverables (COMPLETE)

The following files were created:
- `backend/models/mermaid_schemas.py` — Pydantic models for AST and API objects.
- `backend/core/parsing/mermaid_parser.py` — Pure-Python RegExp-based parser for Mermaid diagrams.
- `backend/core/parsing/graph_compiler.py` — Compiler to turn MermaidAST into an ArchitectureGraph.
- `backend/routers/parsing.py` — API endpoints for diagram parsing.

---

## Phase 6 Deliverables (COMPLETE)

The following files were created:
- `backend/models/persona_schemas.py` — Pydantic schemas for `PersonaConfig`, `PersonaType`, `AnalysisDimension`, `ScoringWeight`, `PenaltyPattern`, `RewardPattern`, and `RAGQueryHint`.
- `backend/core/agents/__init__.py` — Package exports for all debater agent configurations and prompt builder utilities.
- `backend/core/agents/base_persona.py` — `PromptBuilder`, `get_all_persona_configs`, `get_persona_config_by_role`, and `build_agent_prompt` assembly functions.
- `backend/core/agents/cost_optimist.py` — Cost-Optimist agent persona configuration, FinOps system prompt, scoring rubric, penalty/reward patterns, and RAG query hints.
- `backend/core/agents/security_paranoid.py` — Security-Paranoid agent persona configuration, zero-trust system prompt, scoring rubric, penalty/reward patterns, and RAG query hints.
- `backend/core/agents/scalability_realist.py` — Scalability-Realist agent persona configuration, 10x traffic resilience system prompt, scoring rubric, penalty/reward patterns, and RAG query hints.
- `backend/tests/test_persona_schemas.py` — Unit tests for persona schemas (21 tests).
- `backend/tests/test_cost_optimist.py` — Unit tests for Cost-Optimist persona configuration (26 tests).
- `backend/tests/test_security_paranoid.py` — Unit tests for Security-Paranoid persona configuration (26 tests).
- `backend/tests/test_scalability_realist.py` — Unit tests for Scalability-Realist persona configuration (28 tests).
- `backend/tests/test_prompt_builder.py` — Unit tests for prompt construction and persona registry (29 tests).

---

## Phase 12 Deliverables (COMPLETE)

The following files and components were created and finalized:
- `frontend/src/components/TradeOffMatrix.tsx` — Enterprise & Academic-Grade visualization of the Judge's Pareto Synthesis:
  - 3D Multi-Objective Decision Analysis (MODA) vector scoring (\(\vec{f}(x) = [f_{\text{cost}}, f_{\text{sec}}, f_{\text{scal}}] \in [0, 100]^3\)).
  - Interactive SVG Pareto Frontier Scatter Plot with toggleable 2D projections (Cost vs Scale, Cost vs Sec, Sec vs Scale), non-dominated frontier curve, shaded dominated space, and utopia target point.
  - Interactive MODA sensitivity sliders with dynamic linear utility recalculation (\(U(x) = \sum w_i f_i(x)\)) and presets (Balanced, FinOps, Zero-Trust, SRE).
  - Formal pairwise Pareto Dominance proof engine mapping non-dominated solutions (\(\mathcal{P}^*\)) and dominated sub-optimal candidates.
  - Executive quantitative rollup banner: Net Monthly TCO Delta (\$/mo and \$/yr), Mean Security Posture Index, Mean Scalability Score, Mean MODA Utility, and Pareto Frontier Ratio.
  - High-resolution decision table with quantitative dimension score bars (0-100), financial delta tags, security feature tags, latency/throughput indicators, and utility rankings.
  - Expandable Decision Inspector for every candidate decision showing the exact objective vector, formal dominance proof, raw impact breakdown, and linked mitigations.
  - Interactive engineering mitigations tracker with effort estimation, residual risk reduction percentage, status toggles (`Pending` -> `In Progress` -> `Resolved`), and progress bar.
  - Modal detailing formal mathematical foundations (MODA, Pareto Dominance, and Dung's Abstract Argumentation).
  - Multi-format ADR export: Copy JSON, Copy Markdown Architecture Decision Record (ADR), and Download `.md` report with full quantitative telemetry.
- `frontend/src/components/MermaidPreview.tsx` — Client-side interactive SVG Mermaid diagram visualizer with zoom in/out, pan reset, syntax error protection, and dark-mode styling.
- `frontend/src/components/InputPanel.tsx` — Enhanced architectural workspace supporting Plain Text, Mermaid Source editor, Live SVG Preview, and Split View.
- `backend/tests/test_e2e_integration.py` — Comprehensive end-to-end integration test suite (9 tests) passing complex architectural mutations:
  - Monolith-to-microservices mutation (AST parsing & graph compilation).
  - High-throughput serverless pipeline mutation (scoped analysis).
  - FinTech zero-trust ledger mutation (Pareto dominance verification).
  - Adversarial validation retry loop recovery & cycle caps termination.
  - Full FastAPI synchronous (`/debate/run`) and SSE streaming (`/debate/stream`) route lifecycles.
- `backend/main.py` — Updated application version to `1.0.0` and phase status to Phase 12.
- `README.md` — Finalized enterprise-grade repository documentation detailing system architecture, theoretical foundations (Dung's Abstract Argumentation, Pareto Optimality, GraphRAG), local setup guide, and API specification.

---


