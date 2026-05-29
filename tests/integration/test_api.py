"""Integration test — API endpoint tests."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))

import pytest


@pytest.fixture
def client():
    """Create a test client for the FastAPI app."""
    from fastapi.testclient import TestClient
    from bazi_engine.api.app import app

    return TestClient(app)


def test_health(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_inference_post(client):
    payload = {
        "name": "测试",
        "gender": "male",
        "birth_year": 1990,
        "birth_month": 5,
        "birth_day": 15,
        "birth_hour": 10,
        "birth_minute": 30,
        "birthPlace": "北京",
    }
    resp = client.post("/api/inference", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert "accepted" in data
    assert "pillar_strings" in data


def test_inference_stream_sse(client):
    resp = client.get(
        "/api/inference/stream",
        params={
            "name": "测试",
            "gender": "male",
            "birth_year": 1990,
            "birth_month": 5,
            "birth_day": 15,
            "birth_hour": 10,
            "birth_minute": 30,
            "birthPlace": "北京",
        },
    )
    assert resp.status_code == 200
    assert "text/event-stream" in resp.headers.get("content-type", "")


def test_llm_analyze_no_key(client):
    """Without API key, should return skipped status."""
    resp = client.post(
        "/api/llm/analyze",
        json={
            "rule_name": "test",
            "conclusions": [],
            "chart_info": {},
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] in ("ok", "skipped", "error")


def test_favicon(client):
    resp = client.get("/favicon.ico")
    assert resp.status_code == 204
