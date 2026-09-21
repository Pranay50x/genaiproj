# Multi-Agent Consensus & Argumentation Engine

> An autonomous system-design analysis platform using adversarial AI agents, GraphRAG, and WASM-based circuit breakers for self-healing infrastructure.

---

## What It Does

This engine accepts a system architecture description (plain text or Mermaid.js diagram) and runs it through a structured debate between three opposing AI agents. A high-context Judge agent then synthesizes the debate into a Pareto-optimal **Trade-Off Matrix** that maps recommended architecture, sacrificed metrics, and mandatory mitigations.

Beyond static analysis, the system can autonomously inject **WebAssembly remediation rules** into a service mesh (Envoy/Istio) to dynamically isolate detected root-cause failures without human intervention.

---

## Architecture

```
User Input (Text / Mermaid.js)
        │
        ▼
┌─────────────────────────────────────────┐
│           FastAPI Backend               │
│                                         │
│  ┌──────────────────────────────────┐   │
│  │     LangGraph State Machine      │   │
│  │                                  │   │
│  │  ┌──────────┐  ┌──────────────┐  │   │
│  │  │   Cost   │  │   Security   │  │   │
│  │  │ Optimist │  │  Paranoid    │  │   │
│  │  └──────────┘  └──────────────┘  │   │
│  │        │              │          │   │
│  │        └──────┬───────┘          │   │
│  │               ▼                  │   │
│  │  ┌───────────────────────────┐   │   │
│  │  │   Scalability Realist     │   │   │
│  │  └───────────────────────────┘   │   │
│  │               │                  │   │
│  │               ▼                  │   │
│  │  ┌───────────────────────────┐   │   │
│  │  │   Judge (Gemini API)      │   │   │
│  │  │   Pareto Synthesis        │   │   │
│  │  └───────────────────────────┘   │   │
│  └──────────────────────────────────┘   │
│               │                         │
│               ▼                         │
│  ┌─────────────────────────────────┐    │
│  │   ChromaDB (RAG Context)        │    │
│  │   AWS Well-Architected Docs     │    │
│  └─────────────────────────────────┘    │
└─────────────────────────────────────────┘
        │
        ▼
Trade-Off Matrix JSON  →  Next.js Dashboard
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend API | FastAPI (Python 3.11+) |
| Agent Orchestration | LangGraph |
| LLM — Debaters | Groq API (Llama 3) — high-speed parallel inference |
| LLM — Judge | Google Gemini API — high-context synthesis |
| Vector DB | ChromaDB (HNSW index) |
| Embeddings | sentence-transformers |
| Diagram Parsing | mermaid-parser-py → AST → JSON graph |
| Frontend | Next.js + Tailwind CSS |
| Containerization | Docker + docker-compose |
| Type Checking | Pyright (strict) |
| Linting | ruff |
| CI/CD | GitHub Actions |

---

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Python 3.11+
- API keys: Groq, Google Gemini

### 1. Clone & Configure

```bash
git clone <repo-url>
cd genaiproj
cp backend/.env.example backend/.env
# Edit backend/.env with your API keys
```

### 2. Run with Docker

```bash
docker compose up --build
```

Services:
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **ChromaDB**: http://localhost:8001

### 3. Run Locally (without Docker)

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 4. Health Check

```bash
curl http://localhost:8000/health
# → {"status": "ok", "phase": 1}
```

---

## Project Structure

```
genaiproj/
├── CLAUDE.md              # AI assistant context (read first)
├── README.md              # This file
├── project.md             # Architecture deep-dive
├── phaseplan.md           # 12-phase development roadmap
├── pyproject.toml         # Python project config
├── docker-compose.yml     # Service orchestration
├── .github/workflows/     # CI/CD pipelines
└── backend/
    ├── main.py            # FastAPI entrypoint
    ├── requirements.txt   # Python dependencies
    ├── Dockerfile         # Container image
    ├── .env.example       # Environment template
    ├── routers/           # HTTP route handlers
    ├── core/              # Agent logic, GraphRAG, LangGraph
    └── models/            # Pydantic schemas
```

---

## Development Phases

| Phase | Name | Status |
|---|---|---|
| 1 | Project Scaffolding & Environment Setup | ✅ Complete |
| 2 | Schema Definition & Data Models | ⬜ Pending |
| 3 | Knowledge Corpus Ingestion | ⬜ Pending |
| 4 | Vector Database Deployment | ⬜ Pending |
| 5 | Declarative Diagram Parsing | ⬜ Pending |
| 6 | Debater Persona Engineering | ⬜ Pending |
| 7 | LangGraph State Machine | ⬜ Pending |
| 8 | Adversarial Edge Routing | ⬜ Pending |
| 9 | Judge Synthesis Node | ⬜ Pending |
| 10 | API Endpoint Integration | ⬜ Pending |
| 11 | Frontend Dashboard | ⬜ Pending |
| 12 | Visualization & Polish | ⬜ Pending |

---

## Theoretical Foundations

- **Abstract Argumentation (Dung, 1995)** — Agents attack each other's positions; the "acceptable" arguments form the stable extension.
- **Pareto Optimality** — The Judge selects recommendations where no metric can be improved without sacrificing another.
- **GraphRAG** — Graph-structured retrieval augmented generation for root cause tracing across dependency graphs.

---

## License

MIT