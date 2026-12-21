"""API dependency declarations."""

from typing import cast

from fastapi import Request

from src.domain.fx import FxRateSource
from src.domain.items import ItemSource
from src.domain.onhand import OnhandSource


def get_item_source() -> ItemSource:
    """Provide the configured item source."""

    raise NotImplementedError("bound in create_app")


def get_onhand_source() -> OnhandSource:
    """Provide the configured on-hand source."""

    raise NotImplementedError("bound in create_app")


def get_fx_rate_source(request: Request) -> FxRateSource:
    """Provide the FX source initialized during application lifespan."""

    return cast(FxRateSource, request.app.state.fx_rate_source)
