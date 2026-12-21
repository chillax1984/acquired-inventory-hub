"""API tests for inventory valuation and problem responses."""

from datetime import date
from decimal import Decimal

import httpx
import respx
from fastapi.testclient import TestClient

from src.api.dependencies import (
    get_fx_rate_source,
    get_item_source,
    get_onhand_source,
)
from src.config import Settings
from src.domain.fx import FxRate, FxUnavailableError
from src.domain.items import Item, Page
from src.domain.onhand import OnhandBalance
from src.main import create_app


class SingleItemSource:
    """Source returning one inventory item."""

    def __init__(self, currency: str = "USD") -> None:
        self.currency = currency

    def search(
        self,
        org: str | None,
        q: str | None,
        limit: int,
        offset: int,
    ) -> Page[Item]:
        item = Item(
            item_id=1,
            item_number="SKU-1",
            item_description="test",
            organization_code="ORG",
            status="Active",
            uom="Each",
            item_category="test",
            unit_cost=Decimal("2.50"),
            currency_code=self.currency,
            last_update_date="2026-01-01T00:00:00Z",
        )
        return Page(
            items=[item] if offset == 0 else [],
            total=1,
            limit=limit,
            offset=offset,
        )


class SingleOnhandSource:
    """Source returning one on-hand balance."""

    def list_for_org(self, org: str) -> list[OnhandBalance]:
        return [
            OnhandBalance(
                item_number="SKU-1",
                organization_code="ORG",
                subinventory="BULK",
                quantity=Decimal("2"),
            )
        ]


class FailingFxSource:
    """Source that fails an FX lookup."""

    async def get_rate(self, base: str, quote: str) -> FxRate:
        raise FxUnavailableError("Frankfurter is unavailable")


def create_client(fx_source: object) -> TestClient:
    """Create a client with deterministic valuation dependencies."""

    app = create_app(Settings())
    app.dependency_overrides[get_item_source] = lambda: SingleItemSource()
    app.dependency_overrides[get_onhand_source] = lambda: SingleOnhandSource()
    app.dependency_overrides[get_fx_rate_source] = lambda: fx_source
    return TestClient(app)


def test_valuation_invalid_currency_returns_problem_422() -> None:
    """Invalid currency input is returned as an RFC 7807 response."""

    with create_client(FailingFxSource()) as client:
        response = client.get("/v1/valuation?org=ORG&currency=US")

    assert response.status_code == 422
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json()["title"] == "Invalid currency"
    assert response.json()["status"] == 422


def test_valuation_missing_parameters_returns_problem_with_field_errors() -> None:
    """Missing required query parameters appear in an RFC 7807 errors array."""

    with create_client(FailingFxSource()) as client:
        response = client.get("/v1/valuation")

    assert response.status_code == 422
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json()["title"] == "Request validation failed"
    assert {error["field"] for error in response.json()["errors"]} == {
        "query.org",
        "query.currency",
    }
    assert all(
        "message" in error and "type" in error for error in response.json()["errors"]
    )


def test_valuation_fx_failure_returns_problem_503() -> None:
    """An unavailable FX source is returned as an RFC 7807 response."""

    with create_client(FailingFxSource()) as client:
        response = client.get("/v1/valuation?org=ORG&currency=CAD")

    assert response.status_code == 503
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json()["title"] == "FX source unavailable"
    assert response.json()["status"] == 503


def test_valuation_same_currency_returns_value_without_fx_request() -> None:
    """Same-currency API valuation needs no FX lookup."""

    with create_client(FailingFxSource()) as client:
        response = client.get("/v1/valuation?org=ORG&currency=USD")

    assert response.status_code == 200
    assert response.json()["total"] == "5.00"
    assert response.json()["currency"] == "USD"
    assert response.json()["unmatched_onhand_rows"] == 0
    assert response.json()["lines"][0]["provider"] == "identity"
    assert response.json()["lines"][0]["as_of"] == date.today().isoformat()


def test_openapi_documents_problem_responses_and_decimal_strings() -> None:
    """The API description and problem media types are present in OpenAPI."""

    with create_client(FailingFxSource()) as client:
        openapi = client.get("/openapi.json").json()

    assert "decimal strings" in openapi["info"]["description"]
    item_422 = openapi["paths"]["/v1/items"]["get"]["responses"]["422"]
    valuation_responses = openapi["paths"]["/v1/valuation"]["get"]["responses"]
    assert "application/problem+json" in item_422["content"]
    assert "application/problem+json" in valuation_responses["422"]["content"]
    assert "application/problem+json" in valuation_responses["503"]["content"]


@respx.mock
def test_valuation_uses_lifespan_shared_fx_client() -> None:
    """The app's lifespan-bound Frankfurter source uses its shared client."""

    route = respx.get("https://api.frankfurter.dev/v2/rate/CAD/USD").mock(
        return_value=httpx.Response(
            200,
            text='{"date":"2026-12-20","base":"CAD","quote":"USD","rate":0.75}',
        )
    )
    app = create_app(Settings(fx_base_url="https://api.frankfurter.dev"))
    app.dependency_overrides[get_item_source] = lambda: SingleItemSource("CAD")
    app.dependency_overrides[get_onhand_source] = lambda: SingleOnhandSource()

    with TestClient(app) as client:
        response = client.get("/v1/valuation?org=ORG&currency=USD")

    assert response.status_code == 200
    assert response.json()["total"] == "3.75"
    assert route.call_count == 1
