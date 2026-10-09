"""
routers/

FastAPI route handlers. One module per domain area.

Active modules (by phase):
  Phase 4 → retrieval.py  — POST /retrieval/search, GET /retrieval/status,
                             POST /retrieval/ingest
  Phase 5 → parsing.py    — POST /parsing/mermaid

Future modules:
  Phase 10 → debate.py    → POST /debate/run, GET /debate/stream
  Phase 10 → health.py    → GET /health (moved from main.py)

Routing convention:
  - Routers call core/ functions only — no business logic here.
  - All request/response types use Pydantic models from models/.
"""
