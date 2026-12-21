"""Tests for API dependency declarations."""

import pytest
from fastapi import FastAPI, Request

from src.api.dependencies import get_fx_rate_source, get_item_source, get_onhand_source
from src.domain.fx import FxRate


def test_get_item_source_requires_application_binding() -> None:
    """The application must bind the item-source dependency."""

    with pytest.raises(NotImplementedError, match="bound in create_app"):
        get_item_source()


def test_get_onhand_source_requires_application_binding() -> None:
    """The application must bind the on-hand source dependency."""

    with pytest.raises(NotImplementedError, match="bound in create_app"):
        get_onhand_source()


def test_get_fx_rate_source_returns_lifespan_source() -> None:
    """The FX source dependency reads the source bound in application state."""

    class StubFxRateSource:
        async def get_rate(self, base: str, quote: str) -> FxRate:
            raise NotImplementedError

    app = FastAPI()
    source = StubFxRateSource()
    app.state.fx_rate_source = source
    request = Request({"type": "http", "app": app})

    assert get_fx_rate_source(request) is source
    assert 1 == 2
