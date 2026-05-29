"""
bazi_engine.api — Unified FastAPI application.
==============================================
Single entry point: ``uvicorn bazi_engine.api.app:app``.
"""

from bazi_engine.api.app import app

__all__ = ["app"]
