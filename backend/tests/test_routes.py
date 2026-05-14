"""FastAPI route integration tests (mock mode — no VLM required)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from main import app


@pytest.fixture()
def client(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("VLM_BASE_URL", raising=False)
    monkeypatch.setenv("MOCK_DELAY_SECONDS", "0")
    monkeypatch.setenv("API_KEYS", "")
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "0")
    with TestClient(app, raise_server_exceptions=True) as c:
        yield c


# ---------------------------------------------------------------------------
# /health
# ---------------------------------------------------------------------------

def test_health(client: TestClient) -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


# ---------------------------------------------------------------------------
# /api/v1/channel-constraints
# ---------------------------------------------------------------------------

def test_channel_constraints_amazon(client: TestClient) -> None:
    resp = client.get("/api/v1/channel-constraints/amazon")
    assert resp.status_code == 200
    data = resp.json()
    assert data["max_title_len"] == 200
    assert data["max_bullets"] == 5


def test_channel_constraints_xhs(client: TestClient) -> None:
    resp = client.get("/api/v1/channel-constraints/xiaohongshu")
    assert resp.status_code == 200
    data = resp.json()
    assert data["max_title_len"] == 50
    assert data["max_keyword_phrases"] == 10


# ---------------------------------------------------------------------------
# /api/v1/generate-listing  (mock mode)
# ---------------------------------------------------------------------------

_VALID_B64 = "Zm9v"  # "foo" in base64 — passes size limits in mock mode


def test_generate_listing_mock(client: TestClient) -> None:
    resp = client.post(
        "/api/v1/generate-listing",
        json={
            "image_base64": _VALID_B64,
            "platform": "amazon",
            "language": "en",
            "tone": "professional",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "title" in data
    assert isinstance(data["bullet_points"], list)
    assert isinstance(data["keywords"], list)


def test_generate_listing_bad_base64_returns_422(client: TestClient) -> None:
    resp = client.post(
        "/api/v1/generate-listing",
        json={
            "image_base64": "not!valid@base64###",
            "platform": "amazon",
            "language": "en",
            "tone": "professional",
        },
    )
    assert resp.status_code == 422


def test_generate_listing_payload_too_large_returns_413(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Use a fresh TestClient with a tiny MAX_BASE64_INPUT_CHARS so the limit is active."""
    monkeypatch.delenv("VLM_BASE_URL", raising=False)
    monkeypatch.setenv("MOCK_DELAY_SECONDS", "0")
    monkeypatch.setenv("API_KEYS", "")
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "0")
    monkeypatch.setenv("MAX_BASE64_INPUT_CHARS", "5")
    with TestClient(app, raise_server_exceptions=True) as c:
        resp = c.post(
            "/api/v1/generate-listing",
            json={
                "image_base64": "x" * 20,
                "platform": "amazon",
                "language": "en",
                "tone": "professional",
            },
        )
    assert resp.status_code == 413


# ---------------------------------------------------------------------------
# /api/v1/generate-listing-stream  (mock mode)
# ---------------------------------------------------------------------------

def test_generate_listing_stream_mock(client: TestClient) -> None:
    import json as _json

    resp = client.post(
        "/api/v1/generate-listing-stream",
        json={
            "image_base64": _VALID_B64,
            "platform": "amazon",
            "language": "en",
            "tone": "professional",
        },
    )
    assert resp.status_code == 200
    lines = [l for l in resp.text.strip().splitlines() if l]
    parsed = [_json.loads(l) for l in lines]
    types = [p["type"] for p in parsed]
    assert "result" in types
    result_line = next(p for p in parsed if p["type"] == "result")
    assert "listing" in result_line
    assert "title" in result_line["listing"]


# ---------------------------------------------------------------------------
# Auth middleware
# ---------------------------------------------------------------------------

@pytest.fixture()
def auth_client(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("VLM_BASE_URL", raising=False)
    monkeypatch.setenv("MOCK_DELAY_SECONDS", "0")
    monkeypatch.setenv("API_KEYS", "secret123")
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "0")
    with TestClient(app, raise_server_exceptions=True) as c:
        yield c


def test_auth_rejects_missing_key(auth_client: TestClient) -> None:
    resp = auth_client.post(
        "/api/v1/generate-listing",
        json={"image_base64": _VALID_B64, "platform": "amazon", "language": "en", "tone": "professional"},
    )
    assert resp.status_code == 401


def test_auth_accepts_valid_key(auth_client: TestClient) -> None:
    resp = auth_client.post(
        "/api/v1/generate-listing",
        headers={"x-api-key": "secret123"},
        json={"image_base64": _VALID_B64, "platform": "amazon", "language": "en", "tone": "professional"},
    )
    assert resp.status_code == 200


def test_channel_constraints_no_auth_required(auth_client: TestClient) -> None:
    """channel-constraints is exempt from API key checks."""
    resp = auth_client.get("/api/v1/channel-constraints/amazon")
    assert resp.status_code == 200
