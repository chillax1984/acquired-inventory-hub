"""Unit tests for transient failure handling and FX caching."""

import os
from decimal import Decimal

import httpx
import pytest
import respx

from src.adapters.fx_frankfurter import FrankfurterFxSource
from src.config import Settings
from src.domain.fx import FxUnavailableError, InvalidCurrencyError

BASE_URL = "https://api.frankfurter.dev"
RATE_URL = f"{BASE_URL}/v2/rate/CAD/USD"
RATE_RESPONSE = '{"date":"2026-12-21","base":"CAD","quote":"USD","rate":0.69346}'


@pytest.mark.asyncio
@respx.mock
async def test_retries_server_error_then_succeeds() -> None:
    """A 503 response is retried and a subsequent success is returned."""

    route = respx.get(RATE_URL).mock(
        side_effect=[
            httpx.Response(503),
            httpx.Response(200, text=RATE_RESPONSE),
        ]
    )
    source = FrankfurterFxSource()

    result = await source.get_rate("CAD", "USD")

    assert result.rate == Decimal("0.69346")
    assert route.call_count == 2


@pytest.mark.asyncio
@respx.mock
async def test_retries_rate_limit_then_succeeds() -> None:
    """A 429 response is retried and a subsequent success is returned."""

    route = respx.get(RATE_URL).mock(
        side_effect=[
            httpx.Response(429),
            httpx.Response(200, text=RATE_RESPONSE),
        ]
    )
    source = FrankfurterFxSource()

    result = await source.get_rate("CAD", "USD")

    assert result.rate == Decimal("0.69346")
    assert route.call_count == 2


@pytest.mark.asyncio
@respx.mock
async def test_three_server_errors_raise_fx_unavailable() -> None:
    """Three consecutive server errors are mapped to an unavailable error."""

    route = respx.get(RATE_URL).mock(return_value=httpx.Response(503))
    source = FrankfurterFxSource()

    with pytest.raises(FxUnavailableError, match="HTTP 503"):
        await source.get_rate("CAD", "USD")

    assert route.call_count == 3


@pytest.mark.asyncio
@respx.mock
async def test_non_422_client_error_maps_to_fx_unavailable() -> None:
    """A non-currency client error is not retried and maps to unavailable."""

    route = respx.get(RATE_URL).mock(return_value=httpx.Response(404))
    source = FrankfurterFxSource()

    with pytest.raises(FxUnavailableError, match="HTTP 404"):
        await source.get_rate("CAD", "USD")

    assert route.call_count == 1


@pytest.mark.asyncio
@respx.mock
async def test_three_timeouts_raise_fx_unavailable() -> None:
    """Three consecutive timeouts are mapped to an unavailable error."""

    route = respx.get(RATE_URL).mock(
        side_effect=httpx.ReadTimeout("Frankfurter timed out")
    )
    source = FrankfurterFxSource()

    with pytest.raises(FxUnavailableError, match="Frankfurter request failed"):
        await source.get_rate("CAD", "USD")

    assert route.call_count == 3


@pytest.mark.asyncio
@respx.mock
async def test_three_connection_errors_raise_fx_unavailable() -> None:
    """Three consecutive connection errors are mapped to an unavailable error."""

    route = respx.get(RATE_URL).mock(
        side_effect=httpx.ConnectError("Frankfurter connection failed")
    )
    source = FrankfurterFxSource()

    with pytest.raises(FxUnavailableError, match="Frankfurter connection failed"):
        await source.get_rate("CAD", "USD")

    assert route.call_count == 3


@pytest.mark.asyncio
@respx.mock
async def test_rate_is_cached_within_ttl() -> None:
    """Currency codes normalize to the same cache entry without HTTP."""

    route = respx.get(RATE_URL).mock(
        return_value=httpx.Response(200, text=RATE_RESPONSE)
    )
    source = FrankfurterFxSource()

    first = await source.get_rate(" cad ", " usd ")
    second = await source.get_rate("CAD", "USD")

    assert first is second
    assert route.call_count == 1


@pytest.mark.asyncio
@respx.mock
async def test_uses_injected_shared_http_client() -> None:
    """The adapter sends requests through its injected HTTP client."""

    route = respx.get(RATE_URL).mock(
        return_value=httpx.Response(200, text=RATE_RESPONSE)
    )
    async with httpx.AsyncClient() as client:
        source = FrankfurterFxSource(client=client)

        result = await source.get_rate("CAD", "USD")

    assert result.rate == Decimal("0.69346")
    assert route.call_count == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("base", ["US", "USDX", "../x"])
@respx.mock
async def test_invalid_currency_code_is_rejected_without_request(base: str) -> None:
    """Invalid currency codes fail validation before making an HTTP request."""

    source = FrankfurterFxSource()

    with pytest.raises(InvalidCurrencyError, match="Invalid currency code"):
        await source.get_rate(base, "USD")

    assert respx.calls.call_count == 0


@pytest.mark.asyncio
@respx.mock
async def test_malformed_rate_response_raises_fx_unavailable() -> None:
    """An invalid JSON response is mapped to an unavailable error."""

    respx.get(RATE_URL).mock(return_value=httpx.Response(200, text="not JSON"))
    source = FrankfurterFxSource()

    with pytest.raises(FxUnavailableError, match="invalid rate data"):
        await source.get_rate("CAD", "USD")


def test_fx_base_url_comes_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """The FX_BASE_URL environment variable overrides the default."""

    monkeypatch.setenv("FX_BASE_URL", "https://fx.example")

    assert Settings().fx_base_url == "https://fx.example"


@pytest.mark.asyncio
@pytest.mark.live
@pytest.mark.skipif(
    os.environ.get("RUN_LIVE_FX_TESTS") != "1",
    reason="set RUN_LIVE_FX_TESTS=1 to call the real Frankfurter API",
)
async def test_live_frankfurter_rate_is_available() -> None:
    """An optional smoke test against the real Frankfurter API."""

    rate = await FrankfurterFxSource().get_rate("CAD", "USD")

    assert rate.base == "CAD"
    assert rate.quote == "USD"
    assert rate.rate > 0
