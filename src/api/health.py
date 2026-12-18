"""Health check API route."""

from typing import Annotated

from fastapi import APIRouter, Depends

from src.config import Settings, get_settings

router = APIRouter()


@router.get("/v1/health")
def health(settings: Annotated[Settings, Depends(get_settings)]) -> dict[str, str]:
    """Return API health and configured application version."""

    return {"status": "ok", "version": settings.app_version}
