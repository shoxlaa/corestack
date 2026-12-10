import importlib

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(monkeypatch):
    """Fresh app with a known chaos token and default (healthy) state."""
    monkeypatch.setenv("CHAOS_TOKEN", "test-token")
    monkeypatch.setenv("APP_VERSION", "test")
    monkeypatch.delenv("FAULT_LATENCY_MS", raising=False)
    monkeypatch.delenv("FAULT_ERROR_RATE", raising=False)
    from app import main

    importlib.reload(main)
    return TestClient(main.app)


def test_root_returns_identity(client):
    body = client.get("/").json()
    assert body["service"] == "demo-api"
    assert body["version"] == "test"
    assert body["pod"]


def test_health_and_ready(client):
    assert client.get("/healthz").status_code == 200
    assert client.get("/readyz").status_code == 200


def test_chaos_requires_valid_token(client):
    assert client.post("/chaos", json={"error_rate": 1}).status_code == 401
    r = client.post("/chaos", json={"error_rate": 1}, headers={"X-Chaos-Token": "wrong"})
    assert r.status_code == 401


def test_injected_errors(client):
    headers = {"X-Chaos-Token": "test-token"}
    assert client.post("/chaos", json={"error_rate": 1}, headers=headers).status_code == 200
    assert client.get("/").status_code == 500
    client.post("/chaos", json={"error_rate": 0}, headers=headers)
    assert client.get("/").status_code == 200


def test_readiness_can_be_dropped(client):
    headers = {"X-Chaos-Token": "test-token"}
    client.post("/chaos", json={"ready": False}, headers=headers)
    assert client.get("/readyz").status_code == 503
    assert client.get("/healthz").status_code == 200


def test_chaos_validates_input(client):
    headers = {"X-Chaos-Token": "test-token"}
    assert client.post("/chaos", json={"error_rate": 2}, headers=headers).status_code == 422


def test_chaos_disabled_without_token(monkeypatch):
    monkeypatch.setenv("CHAOS_TOKEN", "")
    from app import main

    importlib.reload(main)
    c = TestClient(main.app)
    assert c.post("/chaos", json={"error_rate": 1}).status_code == 403


def test_work_burns_cpu(client):
    body = client.get("/work", params={"cpu_ms": 20}).json()
    assert body["cpu_ms"] == 20
    assert body["iterations"] > 0
