# MACE — Multi-Agent Consensus & Argumentation Engine

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688.svg)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-StateGraph-orange.svg)](https://langchain-ai.github.io/langgraph/)
[![Next.js 16](https://img.shields.io/badge/Next.js-16.4-black.svg)](https://nextjs.org/)
[![Tailwind CSS v4](https://img.shields.io/badge/Tailwind-v4.0-38bdf8.svg)](https://tailwindcss.com/)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-HNSW-purple.svg)](https://www.trychroma.com/)
[![Pytest Passed](https://img.shields.io/badge/Tests-359%20Passed-success.svg)](https://docs.pytest.org/)
[![Type Checking](https://img.shields.io/badge/Pyright-Strict%20Mode-blue.svg)](https://microsoft.github.io/pyright/)
[![Linting](https://img.shields.io/badge/Ruff-Compliant-black.svg)](https://beta.ruff.rs/)

> An enterprise-grade, autonomous platform for distributed system-design analysis and remediation using adversarial AI agent debate, Dung's Abstract Argumentation, GraphRAG, and Google Gemini Pareto-dominant synthesis.

---

## Table of Contents

- [Overview & Core Value](#overview--core-value)
- [System Architecture](#system-architecture)
- [Theoretical Foundations](#theoretical-foundations)
  - [1. Dung's Abstract Argumentation Framework (1995)](#1-dungs-abstract-argumentation-framework-1995)
  - [2. Pareto Optimality & Multi-Objective Decision Analysis (MODA)](#2-pareto-optimality--multi-objective-decision-analysis-moda)
  - [3. GraphRAG & Topological System Grounding](#3-graphrag--topological-system-grounding)
- [Agent Personas & Rubrics](#agent-personas--rubrics)
- [Tech Stack](#tech-stack)
- [Phase Roadmap (12 / 12 Complete)](#phase-roadmap-12--12-complete)
- [Directory Structure](#directory-structure)
- [Quick Start Guide](#quick-start-guide)
  - [Prerequisites](#prerequisites)
  - [1. Clone & Configure Environment](#1-clone--configure-environment)
  - [2. Option A: Docker Compose (Recommended)](#2-option-a-docker-compose-recommended)
  - [3. Option B: Local Development](#3-option-b-local-development)
- [API Reference](#api-reference)
  - [Endpoints](#endpoints)
  - [SSE Stream Event Protocol](#sse-stream-event-protocol)
- [Testing & Quality Assurance](#testing--quality-assurance)
- [License](#license)

---

## Overview & Core Value

Modern cloud infrastructure is fraught with architectural conflicts:
- **FinOps engineers** demand cost minimization, spot instances, and auto-pausing serverless workloads.
- **Security architects** mandate zero-trust networks, end-to-end mutual TLS, and dedicated hardware security modules.
- **Reliability and SRE teams** require active-active cross-region replicas, read-through cache clusters, and over-provisioned buffers to survive 10x traffic surges.

Human architectural review boards (ARBs) often suffer from subjective bias, organizational silos, and prolonged decision latency. 

**MACE (Multi-Agent Consensus & Argumentation Engine)** automates this process:
1. Accepts plain-text architectures or declarative **Mermaid.js diagrams**.
2. Compiles diagrams into an Abstract Syntax Tree (AST) and topological **ArchitectureGraph**.
3. Injects semantically retrieved engineering patterns from **AWS Well-Architected Framework whitepapers** via **ChromaDB Vector DB**.
4. Conducts an adversarial, multi-round debate between persona-constrained debater agents powered by **Groq Llama 3** (Cost-Optimist, Security-Paranoid, Scalability-Realist).
5. Routes arguments through adversarial edges with schema validation and circular-logic cycle termination.
6. Synthesizes the debate history using a **Google Gemini 1.5 Pro Judge node** strictly constrained by **Pareto Optimality**, outputting an enterprise **Trade-Off Matrix**, mandatory engineering mitigations, and an exportable Architecture Decision Record (ADR).

---

## System Architecture

```mermaid
flowchart TD
    User([User / System Architect]) --> UI[Next.js 16 Dashboard\nTailwind CSS v4 + Mermaid Visualizer]
    
    subgraph FastAPI Backend
        API[FastAPI Gateway\n/debate/run & /debate/stream]
        Parser[Mermaid AST Parser\n& Graph Compiler]
        
        subgraph GraphRAG Knowledge Grounding
            Chroma[(ChromaDB HNSW Vector DB\nAWS Well-Architected Corpus)]
            Retriever[sentence-transformers\nDense Vector Search]
        end

        subgraph LangGraph Adversarial State Machine
            CI[Context Injection Node]
            
            subgraph Debater Agents [Groq API - Llama 3 Inference]
                Cost[Cost-Optimist\nFinOps Constraints]
                Sec[Security-Paranoid\nZero-Trust Protocols]
                Scal[Scalability-Realist\n10x Traffic Resilience]
            end
            
            Val[Validation Node\nSchema Verification & Circular Logic Filter]
            Inc[Increment Round Node\nCycle Caps Enforcement]
            
            Judge[The Judge Node\nGoogle Gemini 1.5 Pro\nPareto Dominance Synthesis]
        end
    end

    UI -->|Mermaid / Text Code| API
    API --> Parser
    Parser --> CI
    Chroma <--> Retriever <--> CI
    CI --> Cost & Sec & Scal
    Cost & Sec & Scal --> Val
    Val -->|Retry if invalid| Cost & Sec & Scal
    Val -->|Valid & Round < Max| Inc --> CI
    Val -->|Valid & Round >= Max| Judge
    Judge -->|Trade-Off Matrix JSON / SSE Events| UI
```

---

## Theoretical Foundations

MACE replaces conventional single-prompt LLM summaries with formal mathematical and game-theoretic foundations.

### 1. Dung's Abstract Argumentation Framework (1995)

The debate interaction is formally modeled as an **Abstract Argumentation Framework**:

$$\mathcal{AF} = \langle \mathcal{A}, \mathcal{R} \rangle$$

Where:
- $\mathcal{A}$ is the finite set of structured architectural arguments:
  $$A_i = \langle \text{claim}, \text{evidence}, \text{confidence}, \text{affected\_components} \rangle$$
- $\mathcal{R} \subseteq \mathcal{A} \times \mathcal{A}$ is a binary attack relation, where $(A_i, A_j) \in \mathcal{R}$ denotes that argument $A_i$ directly attacks or rebuts $A_j$.

#### Admissibility & Stability Criteria
- A set of arguments $S \subseteq \mathcal{A}$ is **conflict-free** if no argument in $S$ attacks another in $S$.
- An argument $A \in \mathcal{A}$ is **acceptable** with respect to $S$ if $S$ defends $A$ against all attacks from $\mathcal{A} \setminus S$.
- A conflict-free set $S$ is **admissible** if every element in $S$ is acceptable with respect to $S$.
- The **Grounded Extension** yields the least fixed point of Dung's characteristic function, preventing agents from entering infinite circular deadlocks through cycle-capped edge transitions.

### 2. Pareto Optimality & Multi-Objective Decision Analysis (MODA)

Architecture decisions involve trade-offs across competing objective functions:

$$\vec{f}(x) = \big( f_{\text{cost}}(x), \, f_{\text{security}}(x), \, f_{\text{scalability}}(x) \big)$$

#### Formal Dominance
A candidate architectural decision $x_1$ strictly **dominates** another decision $x_2$ ($x_1 \succ x_2$) if and only if:

$$\forall i \in \{\text{cost}, \text{security}, \text{scalability}\}, \quad f_i(x_1) \ge f_i(x_2)$$
$$\text{and } \exists j \in \{\text{cost}, \text{security}, \text{scalability}\}, \quad f_j(x_1) > f_j(x_2)$$

#### Pareto Frontier Synthesis
The Judge agent cannot favor any persona. Instead, it extracts the **Pareto Optimal Frontier** $\mathcal{P}^*$:

$$\mathcal{P}^* = \{ x^* \in \mathcal{X} \mid \nexists x \in \mathcal{X} \text{ such that } x \succ x^* \}$$

Any metric sacrifice must be explicitly declared as a **Sacrificed Metric** with compensating **Mandatory Engineering Mitigations**.

### 3. GraphRAG & Topological System Grounding

Rather than searching isolated text passages, MACE embeds:
- **Topological subgraphs** (component nodes, communication edges, dependency paths).
- **Domain whitepapers**: AWS Well-Architected Framework (Cost Optimization, Security, Reliability, Performance Efficiency, Operational Excellence, Sustainability).
- **HNSW Semantic Vector Retrieval**: Cosine distance indexing with sentence-transformers (`all-MiniLM-L6-v2`) provides real-time grounding to eliminate LLM hallucination.

---

## Agent Personas & Rubrics

| Agent | Icon | Role & Stance | Scoring Focus | Penalty Triggers |
|---|:---:|---|---|---|
| **Cost-Optimist** | 💰 | FinOps advocate | Minimizes idle compute, promotes serverless & spot instances | Penalizes over-provisioned VMs, redundant idle standby, expensive enterprise licenses |
| **Security-Paranoid** | 🛡️ | Zero-trust enforcer | Enforces mTLS, encryption at rest/transit, FIPS 140-2 Level 3 | Penalizes unsegmented networks, shared credentials, unauthenticated ingress |
| **Scalability-Realist** | ⚡ | High-throughput SRE | Survives 10x traffic spikes, optimizes p99 latency | Penalizes synchronous bottlenecks, lack of caching, single points of failure (SPOF) |
| **The Judge** | ⚖️ | Pareto synthesizer | Objective MODA analysis | Penalizes subjective conversational summaries, bias toward any single agent |

---

## Tech Stack

| Layer | Technology | Version | Purpose |
|---|---|---|---|
| **Backend API** | FastAPI + Uvicorn | 0.115+ / Python 3.11+ | High-throughput asynchronous REST API & SSE streaming |
| **Orchestration** | LangGraph | 0.2+ | Directed acyclic & cyclic StateGraph state machines |
| **Debater LLM** | Groq API (Llama 3) | 70B / 8B | Sub-second inference for multi-agent turn debates |
| **Judge LLM** | Google Gemini API | 1.5 Pro / Flash | High-context window Pareto frontier synthesis |
| **Vector DB** | ChromaDB | 0.5+ | Local HNSW vector database with ephemeral in-memory fallback |
| **Embeddings** | sentence-transformers | `all-MiniLM-L6-v2` | Dense semantic vector representation |
| **Diagram Parsing** | Pure-Python Parser | Custom regex AST | Declarative Mermaid flowchart AST & Graph compilation |
| **Frontend UI** | Next.js 16 + React 19 | Turbopack | Modern glassmorphism dashboard with real-time SSE stream |
| **Styling** | Tailwind CSS v4 | v4.0 | HSL tailored design system with custom agent color palettes |
| **Diagram Visualizer** | Mermaid.js | 11.x | Client-side reactive SVG architecture diagram renderer |
| **Type Safety** | Pyright | Strict Mode | Comprehensive type validation across backend |
| **Lint & Formatting** | Ruff | 0.8+ | Ultra-fast linter & formatter enforcing PEP 8 |

---

## Phase Roadmap (12 / 12 Complete)

| Phase | Milestone | Deliverables | Status |
|:---:|---|---|:---:|
| **1** | Project Scaffolding & Environment Setup | Directory structure, pyproject.toml, Docker Compose, CI lint workflow | ✅ **COMPLETE** |
| **2** | Schema Definition & Data Models | Pydantic v2 schemas (`input_schemas.py`, `graph_state.py`, `agent_output.py`) | ✅ **COMPLETE** |
| **3** | Knowledge Corpus Ingestion | AWS Well-Architected Framework, system design corpus, recursive text chunker | ✅ **COMPLETE** |
| **4** | Vector Database Deployment (RAG Setup) | ChromaDB HNSW client, embedding pipeline, top-K retrieval endpoints | ✅ **COMPLETE** |
| **5** | Declarative Diagram Parsing (Mermaid.js) | Pure-Python Mermaid AST parser, graph compiler, `/parsing/mermaid` API | ✅ **COMPLETE** |
| **6** | Debater Persona Engineering | Cost, Security, and Scalability system prompts, rubrics, and unit tests | ✅ **COMPLETE** |
| **7** | LangGraph State Machine Construction | StateGraph assembly, parallel fan-out / sequential pipelines, Groq client | ✅ **COMPLETE** |
| **8** | Adversarial Edge Routing & Validation | Output schema validation, circular logic detection, cycle caps (max rounds) | ✅ **COMPLETE** |
| **9** | The Judge Synthesis Node | Google Gemini API integration, Pareto prompt builder, Trade-Off Matrix schema | ✅ **COMPLETE** |
| **10** | API Endpoint Integration | `/debate/run`, `/debate/stream` (SSE), timeout and rate-limit exception handlers | ✅ **COMPLETE** |
| **11** | Frontend Dashboard Scaffolding | Next.js 16, live node execution tracker, transcript feed with agent filters | ✅ **COMPLETE** |
| **12** | Visualization & Polish | Enterprise Trade-Off Matrix UI, live Mermaid visualizer, ADR export, E2E tests | ✅ **COMPLETE** |

---

## Directory Structure

```
genaiproj/
├── CLAUDE.md                     # Assistant context & architecture specification
├── README.md                     # This file (Enterprise documentation)
├── project.md                    # Deep architectural design document
├── phaseplan.md                  # 12-phase development roadmap
├── pyproject.toml                # Python project configuration (pyright + ruff)
├── docker-compose.yml            # Multi-container orchestration (Backend + ChromaDB)
├── .github/workflows/
│   └── lint.yml                  # GitHub Actions CI: ruff check/format + pyright strict
├── frontend/                     # Next.js 16 + Tailwind CSS v4 Dashboard
│   ├── package.json
│   ├── next.config.ts
│   └── src/
│       ├── app/
│       │   ├── globals.css       # HSL design tokens, glassmorphism, agent glows
│       │   ├── layout.tsx
│       │   └── page.tsx          # Main dashboard coordinator
│       ├── components/
│       │   ├── Header.tsx        # System branding & real-time badge
│       │   ├── InputPanel.tsx    # Multi-mode input (Text, Mermaid) & presets
│       │   ├── MermaidPreview.tsx# Live reactive Mermaid SVG visualizer with zoom
│       │   ├── ControlBar.tsx    # Rounds, debate modes, scopes & triggers
│       │   ├── ExecutionTracker.tsx # Animated LangGraph node visualizer
│       │   ├── TranscriptFeed.tsx# Live debate stream cards with agent filters
│       │   └── TradeOffMatrix.tsx# Enterprise Pareto synthesis table & ADR export
│       ├── hooks/
│       │   └── useDebateStream.ts# Server-Sent Events (SSE) streaming hook
│       └── types/
│           └── debate.ts         # TypeScript interfaces mirroring backend schemas
└── backend/
    ├── main.py                   # FastAPI entrypoint (Phase 12 v1.0.0)
    ├── requirements.txt          # Python dependencies
    ├── Dockerfile                # Production container image
    ├── .env.example              # Environment variables template
    ├── routers/                  # Route handlers (delegates to core/)
    │   ├── debate.py             # Execution & SSE streaming endpoints
    │   ├── parsing.py            # Mermaid diagram parsing endpoint
    │   └── retrieval.py          # Vector semantic search endpoint
    ├── core/                     # Core business logic & LangGraph graphs
    │   ├── ingestion/            # Whitepaper corpus, chunker & embedder
    │   ├── vectordb/             # ChromaDB client & retriever
    │   ├── parsing/              # Mermaid AST parser & graph compiler
    │   ├── agents/               # Debater personas, Groq & Gemini Judge nodes
    │   └── graphs/               # LangGraph state machine, routing & validation
    ├── models/                   # Pydantic v2 schemas and graph state
    └── tests/                    # 359 Pytest unit and integration tests
        ├── test_e2e_integration.py # Phase 12 end-to-end architectural mutations
        ├── test_debate_api.py    # API endpoints & SSE streaming tests
        ├── test_judge.py         # Gemini client & Pareto synthesis tests
        ├── test_routing.py       # Validation loops & cycle caps tests
        └── ... (23 test modules)
```

---

## Quick Start Guide

### Prerequisites
- **Docker & Docker Compose** (for containerized deployment), or
- **Python 3.11+** and **Node.js 20+** (for bare-metal development).
- API Keys:
  - `GROQ_API_KEY` (Free tier available at [console.groq.com](https://console.groq.com/))
  - `GEMINI_API_KEY` (Free tier available at [aistudio.google.com](https://aistudio.google.com/))

### 1. Clone & Configure Environment

```bash
git clone https://github.com/your-org/genaiproj.git
cd genaiproj

# Configure backend environment variables
cp backend/.env.example backend/.env
# Edit backend/.env with your API keys:
# GROQ_API_KEY=gsk_...
# GEMINI_API_KEY=AIza...
```

### 2. Option A: Docker Compose (Recommended)

Start the backend and ChromaDB services:

```bash
docker compose up --build -d
```

- **Backend API**: `http://localhost:8000`
- **Swagger Documentation**: `http://localhost:8000/docs`
- **ChromaDB**: `http://localhost:8001`

Start the frontend dashboard:

```bash
cd frontend
npm install
npm run dev
```

Visit **`http://localhost:3000`** in your browser.

### 3. Option B: Local Development

#### Backend
```bash
cd backend
python -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install --pre -r requirements.txt

# Run the FastAPI server
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

#### Frontend
```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000` to interact with the dashboard.

---

## API Reference

### Endpoints

| Method | Route | Description |
|---|---|---|
| `GET` | `/health` | Service health status, active phase, and version (`v1.0.0`) |
| `POST` | `/parsing/mermaid` | Parse Mermaid flowchart into AST and ArchitectureGraph |
| `POST` | `/retrieval/query` | Top-K semantic search against AWS Well-Architected corpus |
| `POST` | `/debate/run` | Execute synchronous multi-agent debate and return Trade-Off Matrix |
| `POST` | `/debate/stream` | Stream real-time debate progress via Server-Sent Events (SSE) |

### SSE Stream Event Protocol

When calling `POST /debate/stream`, the backend streams event envelopes formatted as:

```
event: <event_type>
data: {"event_type": "<event_type>", "node_name": "...", "round_number": 1, "data": {...}}
```

#### Event Lifecycle
1. `debate_started`: Debate initiated with input configuration.
2. `round_started`: New argumentation cycle started (`current_round`).
3. `node_started`: Specific agent node activated (e.g. `cost_optimist`).
4. `node_completed`: Agent produced structured claim, evidence, and critique.
5. `validation_result`: Output passed schema & circular-logic verification.
6. `round_completed`: All active debaters finished current round.
7. `judge_started`: Google Gemini Judge activated for Pareto synthesis.
8. `judge_completed`: Final Pareto Trade-Off Matrix generated.
9. `debate_completed`: Stream concludes with full response payload.

---

## Testing & Quality Assurance

MACE maintains a zero-compromise testing and typing policy:

```bash
# 1. Run full Pytest test suite (359 passing tests)
source backend/.venv/bin/activate
pytest backend/tests/ -v

# 2. Strict type check with Pyright
cd backend && pyright .

# 3. Code formatting & lint check with Ruff
ruff check backend/ && ruff format --check backend/

# 4. Frontend ESLint & production build verification
cd ../frontend
npm run lint
npm run build
```

---

## License

Distributed under the **MIT License**. See `LICENSE` for more information.