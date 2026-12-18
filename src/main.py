"""FastAPI application entry point."""

from fastapi import FastAPI

from src.api.health import router as health_router
from src.api.items import router as items_router
from src.config import Settings, get_settings


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create the FastAPI application with the supplied or default settings."""
def create_app(settings: Settings | None = None) -> FastAPI:
    """Create the FastAPI application with the supplied or default settings."""

    app_settings = settings or get_settings()
    app = FastAPI(
        title="Acquired Inventory Hub",
        version=app_settings.app_version,
    )
    app.dependency_overrides[get_settings] = lambda: app_settings
    app.include_router(health_router)
    app.include_router(items_router)
    return app


app = create_app()
