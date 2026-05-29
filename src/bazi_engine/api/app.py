"""
FastAPI application — Unified BaZi Inference API.
==================================================
Single entry point for all API endpoints:

  GET  /api/health               — Health check
  POST /api/inference            — Full synchronous inference
  GET  /api/inference/stream     — SSE 6-step progressive push
  POST /api/llm/analyze          — DeepSeek empathetic narrative
  GET  /api/llm/analyze/stream   — DeepSeek streaming narrative

Start::

    uvicorn bazi_engine.api.app:app --reload --port 8000
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.responses import Response

from bazi_engine.api.middleware import setup_middleware
from bazi_engine.api.routes.health import router as health_router
from bazi_engine.api.routes.inference import router as inference_router
from bazi_engine.api.routes.llm import router as llm_router

app = FastAPI(
    title="BaZi Engine API",
    version="1.0.0",
    description="Unified BaZi inference engine with four-school consensus, "
    "temporal analysis, and meta-cognitive governance.",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)

# ── Middleware ──
setup_middleware(app)

# ── Routes ──
app.include_router(health_router, prefix="/api")
app.include_router(inference_router, prefix="/api")
app.include_router(llm_router, prefix="/api")


# ── Misc ──


@app.get("/favicon.ico", include_in_schema=False)
async def favicon() -> Response:
    """Prevent 404 noise from browser favicon requests."""
    return Response(status_code=204)


# ── Startup info ──


@app.on_event("startup")
async def _startup() -> None:
    """Log startup info."""
    from bazi_engine.api.routes.inference import _get_rules

    rules = _get_rules()
    print(f"[bazi-engine] API started with {len(rules)} rules loaded")
