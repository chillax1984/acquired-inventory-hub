"""Frankfurter adapter for foreign-exchange rates."""

import json
from datetime import date
from decimal import Decimal
from typing import TypedDict, cast

import httpx
from cachetools import TTLCache
from pydantic import TypeAdapter, ValidationError
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from src.config import Settings, get_settings
from src.domain.fx import CurrencyCode, FxRate, FxUnavailableError

_CACHE_TTL_SECONDS = 60 * 60
_MAX_CACHE_ENTRIES = 1024
_REQUEST_TIMEOUT = httpx.Timeout(connect=2.0, read=5.0, write=5.0, pool=2.0)
_CURRENCY_CODE_ADAPTER = TypeAdapter(CurrencyCode)


class FrankfurterRatePayload(TypedDict):
    """Frankfurter v2 rate response shape."""

    base: str
    quote: str
    rate: Decimal
    date: str


class _RetryableResponseError(Exception):
    """An HTTP response status that should be retried."""

    def __init__(self, status_code: int) -> None:
        super().__init__(f"Frankfurter returned HTTP {status_code}")


class FrankfurterFxSource:
    """Foreign-exchange source backed by the Frankfurter API."""

    def __init__(self, settings: Settings | None = None) -> None:
        """Initialize the source from application settings."""

        app_settings = settings if settings is not None else get_settings()
        self._base_url = app_settings.fx_base_url.rstrip("/")
        self._cache: TTLCache[tuple[str, str], FxRate] = TTLCache(
            maxsize=_MAX_CACHE_ENTRIES,
            ttl=_CACHE_TTL_SECONDS,
        )

    async def get_rate(self, base: str, quote: str) -> FxRate:
        """Return a cached rate or fetch and cache it from Frankfurter."""

        try:
            normalized_base = _CURRENCY_CODE_ADAPTER.validate_python(
                base.strip().upper()
            )
            normalized_quote = _CURRENCY_CODE_ADAPTER.validate_python(
                quote.strip().upper()
            )
        except ValidationError as exc:
            raise FxUnavailableError(
                f"Invalid currency code for rate {base!r}/{quote!r}"
            ) from exc

        key = (normalized_base, normalized_quote)
        if key in self._cache:
            return self._cache[key]

        try:
            response = await self._request_rate(*key)
            rate_data = cast(
                FrankfurterRatePayload,
                json.loads(response.text, parse_float=Decimal),
            )
            rate = FxRate(
                base=rate_data["base"],
                quote=rate_data["quote"],
                rate=rate_data["rate"],
                as_of=date.fromisoformat(rate_data["date"]),
                provider="Frankfurter",
            )
        except _RetryableResponseError as exc:
            raise FxUnavailableError(
                f"Frankfurter is unavailable for {key[0]}/{key[1]}: {exc}"
            ) from exc
        except (httpx.HTTPError, httpx.InvalidURL) as exc:
            status = (
                f"HTTP {exc.response.status_code}"
                if isinstance(exc, httpx.HTTPStatusError)
                else str(exc)
            )
            raise FxUnavailableError(
                f"Frankfurter request failed for {key[0]}/{key[1]}: {status}"
            ) from exc
        except (KeyError, TypeError, ValueError, ValidationError) as exc:
            raise FxUnavailableError(
                f"Frankfurter returned invalid rate data for {key[0]}/{key[1]}"
            ) from exc

        self._cache[key] = rate
        return rate

    @retry(
        retry=retry_if_exception_type(
            (httpx.TimeoutException, httpx.ConnectError, _RetryableResponseError)
        ),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.1, min=0.1, max=1),
        reraise=True,
    )
    async def _request_rate(self, base: str, quote: str) -> httpx.Response:
        """Fetch one rate, retrying only transient failures."""

        async with httpx.AsyncClient(timeout=_REQUEST_TIMEOUT) as client:
            response = await client.get(f"{self._base_url}/v2/rate/{base}/{quote}")
        if response.status_code == 429 or 500 <= response.status_code < 600:
            raise _RetryableResponseError(response.status_code)
        response.raise_for_status()
        return response
