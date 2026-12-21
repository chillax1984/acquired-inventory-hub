"""Domain models and interfaces for foreign-exchange rates."""

from datetime import date
from decimal import Decimal
from typing import Protocol

from pydantic import BaseModel


class FxRate(BaseModel):
    """A normalized foreign-exchange rate."""

    base: str
    quote: str
    rate: Decimal
    as_of: date
    provider: str


class FxRateSource(Protocol):
    """Interface implemented by foreign-exchange rate sources."""

    async def get_rate(self, base: str, quote: str) -> FxRate:
        """Return the rate from the base currency to the quote currency."""


class FxUnavailableError(Exception):
    """Raised when an exchange rate cannot be retrieved."""
