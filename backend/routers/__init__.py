"""
routers/

FastAPI route handlers. One module per domain area.

Phase 10 will populate this package with:
  - debate.py    → POST /debate/run, GET /debate/stream
  - health.py    → GET /health (moved from main.py)

Routing convention:
  - Routers call core/ functions only — no business logic here.
  - All request/response types use Pydantic models from models/.
"""
