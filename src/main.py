"""FastAPI application entry point."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import cast

import httpx
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from src.adapters.fusion_mock import get_item_source as get_mock_item_source
from src.adapters.fusion_mock_onhand import get_onhand_source as get_mock_onhand_source
from src.adapters.fx_frankfurter import FrankfurterFxSource
from src.api.dependencies import get_item_source, get_onhand_source
from src.api.health import router as health_router
from src.api.items import router as items_router
from src.api.valuation import router as valuation_router
from src.config import Settings, get_settings
from src.domain.fx import FxUnavailableError, InvalidCurrencyError


def _problem(
    status: int,
    title: str,
    detail: str,
    errors: list[dict[str, str]] | None = None,
) -> JSONResponse:
    content: dict[str, object] = {
        "type": "about:blank",
        "title": title,
        "status": status,
        "detail": detail,
    }
    if errors is not None:
        content["errors"] = errors
    return JSONResponse(
        status_code=status,
        content=content,
        media_type="application/problem+json",
    )


async def _invalid_currency_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    return _problem(422, "Invalid currency", str(exc))


async def _fx_unavailable_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    return _problem(503, "FX source unavailable", str(exc))


async def _request_validation_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    validation_error = cast(RequestValidationError, exc)
    errors = [
        {
            "field": ".".join(str(part) for part in error["loc"]),
            "message": error["msg"],
            "type": error["type"],
        }
        for error in validation_error.errors()
    ]
    return _problem(
        422,
        "Request validation failed",
        "One or more request fields are invalid.",
        errors,
    )


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create the FastAPI application with the supplied or default settings."""

    app_settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        async with httpx.AsyncClient() as client:
            app.state.fx_rate_source = FrankfurterFxSource(
                settings=app_settings,
                client=client,
            )
            yield

    app = FastAPI(
        title="Acquired Inventory Hub",
        version=app_settings.app_version,
        description=(
            "A read-only acquired inventory API. Monetary values are represented "
            "as decimal strings to preserve precision."
        ),
        lifespan=lifespan,
    )
    app.dependency_overrides[get_settings] = lambda: app_settings
    app.dependency_overrides[get_item_source] = get_mock_item_source
    app.dependency_overrides[get_onhand_source] = get_mock_onhand_source
    app.add_exception_handler(InvalidCurrencyError, _invalid_currency_handler)
    app.add_exception_handler(FxUnavailableError, _fx_unavailable_handler)
    app.add_exception_handler(RequestValidationError, _request_validation_handler)
    app.include_router(health_router)
    app.include_router(items_router)
    app.include_router(valuation_router)
    return app


app = create_app()
