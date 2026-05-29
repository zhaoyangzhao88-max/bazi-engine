"""
API middleware — CORS and rate limiting configuration.
======================================================
"""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse


# ── CORS ──────────────────────────────────────────────────

_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]


def setup_cors(app: FastAPI, extra_origins: list[str] | None = None) -> None:
    """Configure CORS middleware."""
    origins = list(_ALLOWED_ORIGINS)
    if extra_origins:
        origins.extend(extra_origins)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )


# ── Rate limiting ─────────────────────────────────────────


def setup_rate_limiting(app: FastAPI) -> None:
    """Configure rate limiting via slowapi (if available).

    Gracefully degrades if slowapi is not installed.
    """
    try:
        from slowapi import Limiter
        from slowapi.errors import RateLimitExceeded
        from slowapi.middleware import SlowAPIMiddleware
        from slowapi.util import get_remote_address

        limiter = Limiter(key_func=get_remote_address)
        app.state.limiter = limiter
        app.add_middleware(SlowAPIMiddleware)

        @app.exception_handler(RateLimitExceeded)
        async def _rate_limit_handler(
            request: Request, exc: RateLimitExceeded
        ) -> JSONResponse:
            return JSONResponse(
                status_code=429,
                content={
                    "detail": f"Rate limit exceeded: {exc.detail}",
                },
            )

    except ImportError:
        # slowapi not installed — skip rate limiting
        pass


# ── Utility ───────────────────────────────────────────────


def setup_middleware(
    app: FastAPI,
    extra_origins: list[str] | None = None,
) -> None:
    """Set up all middleware (CORS + rate limiting)."""
    setup_cors(app, extra_origins)
    setup_rate_limiting(app)
