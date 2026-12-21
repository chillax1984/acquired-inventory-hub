"""Domain models and interfaces for on-hand inventory."""

from decimal import Decimal
from typing import Protocol

from pydantic import BaseModel, Field


class OnhandBalance(BaseModel):
    """A normalized on-hand quantity for an item and subinventory."""

    item_number: str
    organization_code: str
    subinventory: str
    quantity: Decimal = Field(ge=0)


class OnhandSource(Protocol):
    """Interface implemented by on-hand inventory sources."""

    def list_for_org(self, org: str) -> list[OnhandBalance]:
        """Return on-hand balances for one organization."""
