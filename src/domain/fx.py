"""Domain models and interfaces for foreign-exchange rates."""

from datetime import date
from decimal import Decimal
from typing import Annotated, Protocol

from pydantic import BaseModel, Field, StringConstraints, TypeAdapter, ValidationError

CurrencyCode = Annotated[str, StringConstraints(pattern=r"^[A-Z]{3}$")]
_CURRENCY_CODE_ADAPTER = TypeAdapter(CurrencyCode)


class InvalidCurrencyError(ValueError):
    """Raised when a currency code is invalid."""


def normalize_currency_code(value: str) -> CurrencyCode:
    """Normalize and validate a currency code."""

    normalized = value.strip().upper()
    try:
        return _CURRENCY_CODE_ADAPTER.validate_python(normalized)
    except ValidationError as exc:
        raise InvalidCurrencyError(f"Invalid currency code: {value!r}") from exc


class FxRate(BaseModel):
    """A normalized foreign-exchange rate."""

    base: CurrencyCode
    quote: CurrencyCode
    rate: Decimal = Field(gt=0)
    as_of: date
    provider: str


class FxRateSource(Protocol):
    """Interface implemented by foreign-exchange rate sources."""

    async def get_rate(self, base: str, quote: str) -> FxRate:
        """Return the rate from the base currency to the quote currency."""


class FxUnavailableError(Exception):
    """Raised when an exchange rate cannot be retrieved."""
