"""Tests for the mock Fusion on-hand source."""

import json
from decimal import Decimal
from pathlib import Path

from src.adapters.fusion_mock_onhand import (
    FusionMockOnhandSource,
    get_onhand_source,
)


def test_maps_fusion_fields_and_filters_by_organization(tmp_path: Path) -> None:
    """Fusion on-hand resource names map to normalized balances."""

    seed_path = tmp_path / "onhand.json"
    seed_path.write_text(
        json.dumps(
            {
                "items": [
                    {
                        "ItemNumber": "CRN-000001",
                        "OrganizationCode": "CRN-DAL",
                        "SubinventoryCode": "BULK",
                        "PrimaryOnhandQuantity": "12.50",
                    },
                    {
                        "ItemNumber": "CRN-000002",
                        "OrganizationCode": "CRN-ATL",
                        "SubinventoryCode": "PICKING",
                        "PrimaryOnhandQuantity": "0.25",
                    },
                ]
            }
        ),
        encoding="utf-8",
    )
    source = FusionMockOnhandSource(seed_path)

    result = source.list_for_org("CRN-DAL")

    assert len(result) == 1
    assert result[0].item_number == "CRN-000001"
    assert result[0].organization_code == "CRN-DAL"
    assert result[0].subinventory == "BULK"
    assert result[0].quantity == Decimal("12.50")
    assert source.list_for_org("CRN-PHX") == []


def test_get_onhand_source_loads_and_caches_seed_source() -> None:
    """The process-wide on-hand source loads the generated seed once."""

    get_onhand_source.cache_clear()

    source = get_onhand_source()

    assert isinstance(source, FusionMockOnhandSource)
    assert source.list_for_org("CRN-DAL")
    assert get_onhand_source() is source
