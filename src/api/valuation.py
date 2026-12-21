"""Inventory valuation API routes."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from src.api.dependencies import (
    get_fx_rate_source,
    get_item_source,
    get_onhand_source,
)
from src.api.problems import problem_response
from src.domain.fx import FxRateSource
from src.domain.items import ItemSource
from src.domain.onhand import OnhandSource
from src.domain.valuation import Valuation, value_inventory

router = APIRouter()


@router.get(
    "/v1/valuation",
    response_model=Valuation,
    responses={
        422: problem_response("Invalid valuation request or currency."),
        503: problem_response("The FX rate source is unavailable."),
    },
)
async def valuation(
    org: Annotated[str, Query()],
    currency: Annotated[str, Query()],
    items: Annotated[ItemSource, Depends(get_item_source)],
    onhand: Annotated[OnhandSource, Depends(get_onhand_source)],
    fx: Annotated[FxRateSource, Depends(get_fx_rate_source)],
) -> Valuation:
    """Value an organization's on-hand inventory in a target currency."""

    return await value_inventory(
        org=org,
        target_currency=currency,
        items=items,
        onhand=onhand,
        fx=fx,
        valuation_date=date.today(),
    )
