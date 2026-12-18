"""Tests for the health endpoint."""

from fastapi.testclient import TestClient

from src.main import app


def test_health_returns_ok() -> None:
    """Health reports ok and the configured application version."""

    with TestClient(app) as client:
        response = client.get("/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": app.version}
