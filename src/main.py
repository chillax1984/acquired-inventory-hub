"""FastAPI application entry point."""

from fastapi import FastAPI

from src.config import get_settings

settings = get_settings()

app = FastAPI(
    title="Acquired Inventory Hub",
    version=settings.app_version,
)


@app.get("/v1/health")
def health() -> dict[str, str]:
    """Return API health and configured application version."""

    return {"status": "ok", "version": settings.app_version}
