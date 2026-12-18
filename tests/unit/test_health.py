"""Tests for the health endpoint."""

from fastapi.testclient import TestClient

from src.config import Settings
from src.main import create_app


def test_health_returns_ok() -> None:
    """Health reports ok and the configured application version."""

    app = create_app(Settings(app_version="9.9.9-test"))
    with TestClient(app) as client:
        response = client.get("/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": "9.9.9-test"}
