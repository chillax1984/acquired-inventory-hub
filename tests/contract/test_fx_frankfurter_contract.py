"""Contract tests for the Frankfurter FX adapter."""

import json
from datetime import date
from decimal import Decimal
from pathlib import Path

import httpx
import pytest
import respx

from src.adapters.fx_frankfurter import FrankfurterFxSource
from src.config import Settings
from src.domain.fx import InvalidCurrencyError

FIXTURE_DIR = Path(__file__).parent / "fixtures"
BASE_URL = "https://api.frankfurter.dev"


@pytest.mark.asyncio
@respx.mock
async def test_rate_fixture_maps_to_domain_rate() -> None:
    """The recorded successful response maps to exact domain values."""

    fixture = (FIXTURE_DIR / "frankfurter_rate_cad_usd.json").read_bytes()
    route = respx.get(f"{BASE_URL}/v2/rate/CAD/USD").mock(
        return_value=httpx.Response(
            200,
            content=fixture,
            headers={"content-type": "application/json"},
        )
    )
    source = FrankfurterFxSource(Settings(fx_base_url=BASE_URL))

    result = await source.get_rate("CAD", "USD")

    assert result.base == "CAD"
    assert result.quote == "USD"
    assert result.rate == Decimal("0.69346")
    assert isinstance(result.rate, Decimal)
    assert result.as_of == date(2026, 12, 21)
    assert result.provider == "Frankfurter"
    assert route.call_count == 1


@pytest.mark.asyncio
@respx.mock
async def test_invalid_currency_fixture_fails_without_retry() -> None:
    """The recorded invalid-currency response is not retried."""

    fixture_path = FIXTURE_DIR / "frankfurter_error_invalid.json"
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    route = respx.get(f"{BASE_URL}/v2/rate/XYZ/USD").mock(
        return_value=httpx.Response(
            fixture["status"],
            content=json.dumps(fixture).encode(),
            headers={"content-type": "application/json"},
        )
    )
    source = FrankfurterFxSource(Settings(fx_base_url=BASE_URL))

    with pytest.raises(InvalidCurrencyError, match="rejected currency code"):
        await source.get_rate("XYZ", "USD")

    assert route.call_count == 1
