"""Inventory item API routes."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from src.api.dependencies import get_item_source
from src.api.problems import problem_response
from src.domain.items import Item, ItemSource, Page

router = APIRouter()


@router.get(
    "/v1/items",
    response_model=Page[Item],
    responses={
        422: problem_response("Invalid query parameters."),
    },
)
def search_items(
    source: Annotated[ItemSource, Depends(get_item_source)],
    org: Annotated[str | None, Query()] = None,
    q: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page[Item]:
    """Search inventory items and return a page of results."""

    return source.search(org=org, q=q, limit=limit, offset=offset)
