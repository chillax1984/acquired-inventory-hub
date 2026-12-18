"""Tests for the mock Fusion item source."""

import json
from pathlib import Path

from src.adapters.fusion_mock import FusionMockItemSource, get_item_source


def test_get_item_source_loads_real_seed() -> None:
    get_item_source.cache_clear()  # lru_cache: start fresh
    source = get_item_source()

    assert isinstance(source, FusionMockItemSource)
    assert source is get_item_source()  # cached: same instance
    page = source.search(org=None, q=None, limit=1, offset=0)
    assert page.total == 300


def write_seed(path: Path) -> None:
    """Write a small Fusion collection for adapter tests."""

    path.write_text(
        json.dumps(
            {
                "items": [
                    {
                        "ItemId": 1,
                        "ItemNumber": "CRN-000001",
                        "ItemDescription": "Stainless steel bracket",
                        "OrganizationCode": "CRN-DAL",
                        "ItemStatusValue": "Inactive",
                        "PrimaryUOMValue": "Each",
                        "ItemCategory": "Fasteners",
                        "UnitCost": "12.34",
                        "CurrencyCode": "USD",
                        "LastUpdateDate": "2025-01-02T03:04:05Z",
                    },
                    {
                        "ItemId": 2,
                        "ItemNumber": "CRN-000002",
                        "ItemDescription": "Industrial pump seal",
                        "OrganizationCode": "CRN-ATL",
                        "ItemStatusValue": "Active",
                        "PrimaryUOMValue": "Box",
                        "ItemCategory": "Pump Components",
                        "UnitCost": "28.50",
                        "CurrencyCode": "CAD",
                        "LastUpdateDate": "2025-02-03T04:05:06Z",
                    },
                    {
                        "ItemId": 3,
                        "ItemNumber": "CRN-000003",
                        "ItemDescription": "BRACKET mounting plate",
                        "OrganizationCode": "CRN-DAL",
                        "ItemStatusValue": "Active",
                        "PrimaryUOMValue": "Each",
                        "ItemCategory": "Hardware",
                        "UnitCost": "7.00",
                        "CurrencyCode": "USD",
                        "LastUpdateDate": "2025-03-04T05:06:07Z",
                    },
                ]
            }
        ),
        encoding="utf-8",
    )


def test_maps_fields_and_filters_by_exact_org_and_case_insensitive_query(
    tmp_path: Path,
) -> None:
    """Mapping normalizes fields and search includes inactive matching items."""

    seed_path = tmp_path / "items.json"
    write_seed(seed_path)
    source = FusionMockItemSource(seed_path)

    result = source.search(org="CRN-DAL", q="bracket", limit=10, offset=0)

    assert result.total == 2
    assert [item.item_id for item in result.items] == [1, 3]
    assert result.items[0].item_number == "CRN-000001"
    assert result.items[0].item_description == "Stainless steel bracket"
    assert result.items[0].status == "Inactive"
    assert result.items[0].uom == "Each"
    assert str(result.items[0].unit_cost) == "12.34"
    assert result.items[0].currency_code == "USD"
    assert result.items[0].last_update_date.isoformat() == "2025-01-02T03:04:05+00:00"

    assert source.search(org="crn-dal", q=None, limit=10, offset=0).total == 0
    assert source.search(org=None, q="crn-000002", limit=10, offset=0).total == 1
