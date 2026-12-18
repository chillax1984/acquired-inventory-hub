"""Domain models and interfaces for inventory items."""

from datetime import datetime
from decimal import Decimal
from typing import Protocol

from pydantic import BaseModel


class Item(BaseModel):
    """A normalized inventory item."""

    item_id: int
    item_number: str
    item_description: str
    organization_code: str
    item_status_value: str
    primary_uom_value: str
    item_category: str
    unit_cost: Decimal
    currency_code: str
    last_update_date: datetime


class Page[T](BaseModel):
    """A page of results and its pagination metadata."""

    items: list[T]
    total: int
    limit: int
    offset: int


class ItemSource(Protocol):
    """Search interface implemented by inventory item sources."""

    def search(
        self,
        org: str | None,
        q: str | None,
        limit: int,
        offset: int,
    ) -> Page[Item]:
        """Return a filtered page of inventory items."""
