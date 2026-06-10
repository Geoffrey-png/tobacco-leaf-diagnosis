"""Smoke tests for basic API availability."""
from fastapi.testclient import TestClient


def test_health_check(client: TestClient):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "tobacco" in data["service"]


def test_model_info_returns_structure(client: TestClient):
    """Model info endpoint should return expected keys even if model isn't loaded yet."""
    resp = client.get("/api/model/info")
    assert resp.status_code == 200
    data = resp.json()
    for key in ("loaded", "status", "model_name", "classes", "message"):
        assert key in data, f"Missing key: {key}"
