"""Frankfurter adapter for foreign-exchange rates."""

import json
import logging
from datetime import date
from decimal import Decimal
from typing import TypedDict, cast

import httpx
from cachetools import TTLCache
from pydantic import ValidationError
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from src.config import Settings, get_settings
from src.domain.fx import (
    FxRate,
    FxUnavailableError,
    InvalidCurrencyError,
    normalize_currency_code,
)

logger = logging.getLogger(__name__)

_CACHE_TTL_SECONDS = 60 * 60
_MAX_CACHE_ENTRIES = 1024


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

    def __init__(
        self,
        settings: Settings | None = None,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        """Initialize the source from application settings."""

        app_settings = settings if settings is not None else get_settings()
        self._base_url = app_settings.fx_base_url.rstrip("/")
        self._client = client
        self._timeout = httpx.Timeout(
            connect=app_settings.fx_connect_timeout_seconds,
            read=app_settings.fx_read_timeout_seconds,
            write=app_settings.fx_read_timeout_seconds,
            pool=app_settings.fx_connect_timeout_seconds,
        )
        self._cache: TTLCache[tuple[str, str], FxRate] = TTLCache(
            maxsize=_MAX_CACHE_ENTRIES,
            ttl=_CACHE_TTL_SECONDS,
        )

    async def get_rate(self, base: str, quote: str) -> FxRate:
        """Return a cached rate or fetch and cache it from Frankfurter."""

        try:
            normalized_base = normalize_currency_code(base)
            normalized_quote = normalize_currency_code(quote)
        except InvalidCurrencyError as exc:
            logger.warning(
                "Invalid FX currency pair %r/%r",
                base,
                quote,
                exc_info=exc,
            )
            raise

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
            logger.warning(
                "Frankfurter unavailable for %s/%s",
                key[0],
                key[1],
                exc_info=exc,
            )
            raise FxUnavailableError(
                f"Frankfurter is unavailable for {key[0]}/{key[1]}: {exc}"
            ) from exc
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 422:
                logger.warning(
                    "Frankfurter rejected currency pair %s/%s",
                    key[0],
                    key[1],
                    exc_info=exc,
                )
                raise InvalidCurrencyError(
                    f"Frankfurter rejected currency code for {key[0]}/{key[1]}"
                ) from exc
            logger.warning(
                "Frankfurter request failed for %s/%s",
                key[0],
                key[1],
                exc_info=exc,
            )
            raise FxUnavailableError(
                f"Frankfurter request failed for {key[0]}/{key[1]}: "
                f"HTTP {exc.response.status_code}"
            ) from exc
        except (httpx.HTTPError, httpx.InvalidURL) as exc:
            logger.warning(
                "Frankfurter request failed for %s/%s",
                key[0],
                key[1],
                exc_info=exc,
            )
            raise FxUnavailableError(
                f"Frankfurter request failed for {base}/{quote}: "
                f"{type(exc).__name__}: {exc!r}"
            ) from exc
        except (KeyError, TypeError, ValueError, ValidationError) as exc:
            logger.warning(
                "Frankfurter returned invalid rate data for %s/%s",
                key[0],
                key[1],
                exc_info=exc,
            )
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

        url = f"{self._base_url}/v2/rate/{base}/{quote}"
        if self._client is not None:
            response = await self._client.get(url, timeout=self._timeout)
        else:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.get(url)
        if response.status_code == 429 or 500 <= response.status_code < 600:
            raise _RetryableResponseError(response.status_code)
        response.raise_for_status()
        return response
