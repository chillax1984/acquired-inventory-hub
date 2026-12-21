"""Tests for FX domain validation."""

from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from src.domain.fx import FxRate


@pytest.mark.parametrize("currency", ["us", "US1", "USDX", "../x"])
def test_fx_rate_rejects_invalid_currency_codes(currency: str) -> None:
    """FX domain rates require three uppercase alphabetic currency letters."""

    with pytest.raises(ValidationError):
        FxRate(
            base=currency,
            quote="USD",
            rate=Decimal("1"),
            as_of=date(2026, 12, 21),
            provider="test",
        )


@pytest.mark.parametrize("rate", [Decimal("0"), Decimal("-1")])
def test_fx_rate_rejects_non_positive_rates(rate: Decimal) -> None:
    """FX domain rates must be strictly positive."""

    with pytest.raises(ValidationError):
        FxRate(
            base="CAD",
            quote="USD",
            rate=rate,
            as_of=date(2026, 12, 21),
            provider="test",
        )
