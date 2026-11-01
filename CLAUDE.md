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
    │   └── __init__.py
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
    │   └── agents/            # Phase 6: Debater Persona Engineering
    │       ├── __init__.py
    │       ├── base_persona.py    # PromptBuilder & registry
    │       ├── cost_optimist.py   # Cost-Optimist persona config
    │       ├── security_paranoid.py  # Security-Paranoid persona config
    │       └── scalability_realist.py # Scalability-Realist persona config
    └── models/                # Pydantic schemas and TypedDicts
        ├── __init__.py
        ├── input_schemas.py   # Architecture input schemas
        ├── graph_state.py     # DebateState TypedDict
        ├── agent_output.py    # Agent & Judge output schemas
        ├── retrieval.py       # Vector DB retrieval schemas
        ├── mermaid_schemas.py # Mermaid AST schemas
        └── persona_schemas.py # Debater persona configuration schemas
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
<<<<<<< Updated upstream
| 7 | LangGraph State Machine Construction | ⬜ Not started |
| 8 | Adversarial Edge Routing & Validation | ⬜ Not started |
| 9 | The Judge Synthesis Node | ⬜ Not started |
| 10 | API Endpoint Integration | ⬜ Not started |
| 11 | Frontend Dashboard Scaffolding | ⬜ Not started |
=======
| **7** | LangGraph State Machine Construction | ✅ **COMPLETE** |
| **8** | Adversarial Edge Routing & Validation | ✅ **COMPLETE** |
| **9** | The Judge Synthesis Node | ✅ **COMPLETE** |
| **10** | API Endpoint Integration | ✅ **COMPLETE** |
| **11** | Frontend Dashboard Scaffolding | ✅ **COMPLETE** |
>>>>>>> Stashed changes
| 12 | Visualization & Polish | ⬜ Not started |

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
CHROMA_HOST=        # ChromaDB host (default: localhost)
CHROMA_PORT=        # ChromaDB port (default: 8001)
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
    pip install --pre -r requirements.txt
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

<<<<<<< Updated upstream
## Next Steps (Phase 7)
=======
## Phase 7 Deliverables (COMPLETE)

The following files were created:
- `backend/core/agents/groq_client.py` — Groq API (Llama 3) client with enforced JSON mode, markdown fence stripping, Pydantic DebaterOutput validation, and deterministic mock generator.
- `backend/core/agents/nodes.py` — LangGraph node functions (`cost_optimist_node`, `security_paranoid_node`, `scalability_realist_node`), sync/async node factories, and transcript formatting.
- `backend/core/graphs/context_injection.py` — RAG context injection connecting ChromaDB vector retriever to the debater prompt builder, query generation from persona hints, and LangGraph node (`rag_context_node`).
- `backend/core/graphs/debate_graph.py` — LangGraph StateGraph builder, parallel fan-out and sequential topologies, compilation, and turn execution runners.
- `backend/core/graphs/__init__.py` — Package exports for all graph and context injection components.
- `backend/tests/test_groq_client.py` — Unit tests for Groq LLM integration, JSON extraction, and mock outputs (9 tests).
- `backend/tests/test_context_injection.py` — Unit tests for context injection, keyword extraction, and RAG node (7 tests).
- `backend/tests/test_debater_nodes.py` — Unit tests for debater node functions and transcript formatting (8 tests).
- `backend/tests/test_debate_graph.py` — Integration tests for StateGraph construction, compilation, parallel fan-out, and async execution (7 tests).

---

## Phase 8 Deliverables (COMPLETE)

The following files were created:
- `backend/core/graphs/routing.py` — Adversarial edge routing and validation module containing `OutputValidator`, `validation_node`, `should_continue_debate`, `increment_round_node`, `RoutedDebateGraphBuilder`, `create_routed_debate_graph`, and sync/async multi-round runners (`run_routed_debate`, `run_routed_debate_async`).
- `backend/core/graphs/__init__.py` — Updated package exports with all Phase 8 routing symbols and builders.
- `backend/core/__init__.py` — Updated core documentation marking Phase 8 as active.
- `backend/tests/test_routing.py` — Comprehensive unit and integration test suite covering schema validation, circular logic detection, validation node retries, conditional edges, cycle caps, and multi-round graph execution.

---

## Phase 9 Deliverables (COMPLETE)

The following files were created:
- `backend/core/agents/judge_persona.py` — Judge persona definition enforcing strict Pareto dominance, MODA principles, zero conversational fluff, system prompts, prompt builder, and debate transcript / RAG context formatters.
- `backend/core/agents/gemini_client.py` — Google Gemini API client (`GeminiJudgeClient`) with structured JSON schema enforcement, automatic mock fallback for offline/test environments (`generate_mock_judge_output`), and sync/async synthesis methods.
- `backend/core/agents/judge_node.py` — LangGraph judge synthesis node (`judge_node`, `judge_node_async`, and factory constructors `create_judge_node`, `create_async_judge_node`), markdown table formatting, state mutation (`final_matrix`, `is_complete = True`), and transcript appending.
- `backend/core/agents/nodes.py` — Re-exported Judge node functions alongside Debater nodes.
- `backend/core/agents/__init__.py` — Package exports for all Judge persona, client, prompt builder, and node symbols.
- `backend/core/graphs/routing.py` — Graph integration adding `NODE_JUDGE = "judge"`, `create_synthesized_debate_graph`, `run_synthesized_debate`, and `run_synthesized_debate_async`, wiring the validation termination edge directly into the Judge node before END.
- `backend/core/graphs/__init__.py` — Package exports for synthesized graph constructors and runners.
- `backend/tests/test_judge.py` — Comprehensive unit and integration test suite (26 tests) covering GeminiConfig, Pareto prompts, mock generator, GeminiJudgeClient, Judge nodes, and end-to-end multi-round synthesized debates (parallel & sequential, sync & async).

---

## Phase 10 Deliverables (COMPLETE)

The following files were created / updated:
- `backend/models/debate_schemas.py` — Pydantic request/response schemas for the debate API: `DebateRequest`, `DebateResponse`, `DebateStreamEvent`, `DebateTranscriptEntry`, `DebateErrorResponse`, `DebateMode`, and `StreamEventType`.
- `backend/routers/debate.py` — FastAPI router with full graph execution (`POST /debate/run`) with timeout protection (408), LLM rate-limit detection (429), and internal error handling (500), plus Server-Sent Events (`POST /debate/stream`) streaming debate progress node-by-node in real-time.
- `backend/tests/test_debate_api.py` — Comprehensive unit and integration test suite (35 tests) covering request/response validation, error classification, SSE serialization, and endpoint behavior with mocked execution.
- `backend/main.py` — Registered `debate_router` under `/debate`, updated API lifespan and health check metadata for Phase 10.
- `backend/models/__init__.py` — Re-exported all Phase 10 debate schema symbols.
- `backend/routers/__init__.py` — Documented `debate.py` as an active Phase 10 router.
- `backend/core/__init__.py` — Updated core documentation marking Phase 10 as active.

---

## Phase 11 Deliverables (COMPLETE)

The following files were created:
- `frontend/package.json` — Next.js 16 (App Router) + React 19 + Tailwind CSS + Lucide React icon library.
- `frontend/src/types/debate.ts` — TypeScript type definitions strictly mirroring backend Pydantic schemas (`DebateRequest`, `DebateResponse`, `DebateStreamEvent`, `JudgeOutput`, `DebaterOutput`, `AgentNodeState`, `DebateUIState`, etc.).
- `frontend/src/lib/api.ts` — Native fetch client with `ReadableStream` for consuming backend Server-Sent Events (`POST /debate/stream`) and one-shot execution (`POST /debate/run`).
- `frontend/src/hooks/useDebateStream.ts` — React hook managing debate SSE stream lifecycle, round progression, node activation states, live transcript appending, and error handling via `useReducer`.
- `frontend/src/app/globals.css` — Dark glassmorphism design system featuring agent-specific color tokens (Cost=emerald, Security=red, Scalability=blue, Judge=amber), glow animations, and responsive scrollbars.
- `frontend/src/components/Header.tsx` — Header component with branding, glowing logo badge, and active debate status indicator.
- `frontend/src/components/AgentNode.tsx` — Visual agent node component with role icons, active pulsing animations, completed status glows, and status badges.
- `frontend/src/components/ExecutionTracker.tsx` — Visual graph component showing debater nodes in a grid connected to the Judge node, with dynamic progress bar and round counter.
- `frontend/src/components/InputPanel.tsx` — Multi-modal input interface supporting plain text and Mermaid.js declarative diagrams, automatic Mermaid syntax detection, character counter, and 3 preloaded architecture presets.
- `frontend/src/components/ControlBar.tsx` — Debate configuration controls: max rounds slider (1-5), execution mode (parallel vs sequential), analysis scope selector, Gemini Judge toggle, and start/stop/reset actions.
- `frontend/src/components/TranscriptFeed.tsx` — Real-time debate transcript feed with persona filtering (All, Cost, Security, Scalability, Judge), structured argument parsing, and auto-scrolling with user-scroll detection.
- `frontend/src/components/TradeOffMatrix.tsx` — Enterprise data table displaying the Judge's final JSON output with recommended architecture, decision impact matrix, mandatory mitigations, consensus points, and sacrificed metrics chips.
- `frontend/src/app/page.tsx` — Fully assembled interactive dashboard wiring all components together with `useDebateStream`.

---

## Next Steps (Phase 12)

When starting Phase 12, implement:
- Trade-Off Matrix UI: Final visual enhancements, export options, and chart/graph visualizers for the Judge's Pareto frontier.
- End-to-End Testing: Integration tests verifying that frontend, FastAPI backend, LangGraph state machine, Groq debater agents, and Gemini Judge operate seamlessly together.
- Documentation: Finalize repository `README.md` detailing architecture, Pareto Optimality, Abstract Argumentation theory, and local setup instructions.

Refer to `phaseplan.md` Phase 12 for the full task list.

>>>>>>> Stashed changes

When starting Phase 7, implement:
- LangGraph node functions for each debating agent (`backend/core/graphs/`)
- Groq API integration (Llama 3) for debater agent generation
- Context injection connecting ChromaDB vector retriever to the debater prompt builder

Refer to `phaseplan.md` Phase 7 for the full task list.
