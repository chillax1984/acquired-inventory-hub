"""API tests for inventory item paging and filters."""

from fastapi.testclient import TestClient

from src.adapters.fusion_mock import get_item_source
from src.domain.items import Item, Page
from src.main import create_app


class FakeItemSource:
    """In-memory item source used by API tests."""

    def __init__(self) -> None:
        self.items = [
            Item(
                item_id=item_id,
                item_number=f"CRN-{item_id:06d}",
                item_description=f"Test part {item_id}",
                organization_code="CRN-DAL" if item_id < 3 else "CRN-ATL",
                item_status_value="Active",
                primary_uom_value="Each",
                item_category="Test Parts",
                unit_cost="1.25",
                currency_code="USD",
                last_update_date="2025-01-01T00:00:00Z",
            )
            for item_id in range(1, 5)
        ]

    def search(
        self,
        org: str | None,
        q: str | None,
        limit: int,
        offset: int,
    ) -> Page[Item]:
        """Filter in-memory items and return the requested page."""

        items = self.items
        if org is not None:
            items = [item for item in items if item.organization_code == org]
        if q is not None:
            term = q.casefold()
            items = [
                item
                for item in items
                if term in item.item_number.casefold()
                or term in item.item_description.casefold()
            ]
        return Page(
            items=items[offset : offset + limit],
            total=len(items),
            limit=limit,
            offset=offset,
        )


def create_test_client() -> TestClient:
    """Create a test client with an in-memory item source."""

    app = create_app()
    app.dependency_overrides[get_item_source] = lambda: FakeItemSource()
    return TestClient(app)


def test_items_filters_and_returns_paged_results() -> None:
    """The endpoint forwards filters and pagination to its injected source."""

    with create_test_client() as client:
        response = client.get("/v1/items?org=CRN-DAL&q=part&limit=1&offset=1")

    assert response.status_code == 200
    assert response.json() == {
        "items": [
            {
                "item_id": 2,
                "item_number": "CRN-000002",
                "item_description": "Test part 2",
                "organization_code": "CRN-DAL",
                "item_status_value": "Active",
                "primary_uom_value": "Each",
                "item_category": "Test Parts",
                "unit_cost": "1.25",
                "currency_code": "USD",
                "last_update_date": "2025-01-01T00:00:00Z",
            }
        ],
        "total": 2,
        "limit": 1,
        "offset": 1,
    }


def test_items_offset_past_end_returns_empty_page() -> None:
    """An offset beyond all matching items returns an empty page."""

    with create_test_client() as client:
        response = client.get("/v1/items?offset=10")

    assert response.status_code == 200
    assert response.json()["items"] == []
    assert response.json()["total"] == 4
    assert response.json()["offset"] == 10


def test_items_limit_one_returns_one_item() -> None:
    """The smallest valid limit returns a single item."""

    with create_test_client() as client:
        response = client.get("/v1/items?limit=1")

    assert response.status_code == 200
    assert len(response.json()["items"]) == 1
    assert response.json()["limit"] == 1


def test_items_rejects_limit_over_maximum() -> None:
    """A limit greater than 100 is rejected by request validation."""

    with create_test_client() as client:
        response = client.get("/v1/items?limit=101")

    assert response.status_code == 422
