"""Mock adapter for Oracle Fusion-style seed item data."""

import json
from datetime import datetime
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from typing import TypedDict, cast

from src.domain.items import Item, ItemSource, Page

SEED_PATH = Path(__file__).resolve().parents[2] / "data" / "seed" / "items.json"


class FusionItem(TypedDict):
    """Fusion REST item resource shape used in the seed collection."""

    ItemId: int
    ItemNumber: str
    ItemDescription: str
    OrganizationCode: str
    ItemStatusValue: str
    PrimaryUOMValue: str
    ItemCategory: str
    UnitCost: str
    CurrencyCode: str
    LastUpdateDate: str


class FusionCollection(TypedDict):
    """Fusion REST collection containing item resources."""

    items: list[FusionItem]


class FusionMockItemSource:
    """Item source backed by the local mock Fusion collection."""

    def __init__(self, seed_path: Path = SEED_PATH) -> None:
        """Load and normalize the seed collection once."""

        payload = cast(
            FusionCollection,
            json.loads(seed_path.read_text(encoding="utf-8")),
        )
        self._items = tuple(self._map_item(item) for item in payload["items"])

    @staticmethod
    def _map_item(item: FusionItem) -> Item:
        """Map Fusion field names to the normalized domain model."""

        return Item(
            item_id=item["ItemId"],
            item_number=item["ItemNumber"],
            item_description=item["ItemDescription"],
            organization_code=item["OrganizationCode"],
            item_status_value=item["ItemStatusValue"],
            primary_uom_value=item["PrimaryUOMValue"],
            item_category=item["ItemCategory"],
            unit_cost=Decimal(item["UnitCost"]),
            currency_code=item["CurrencyCode"],
            last_update_date=datetime.fromisoformat(item["LastUpdateDate"]),
        )

    def search(
        self,
        org: str | None,
        q: str | None,
        limit: int,
        offset: int,
    ) -> Page[Item]:
        """Filter items and return the requested page."""

        filtered_items = self._items
        if org is not None:
            filtered_items = tuple(
                item for item in filtered_items if item.organization_code == org
            )
        if q is not None:
            search_term = q.casefold()
            filtered_items = tuple(
                item
                for item in filtered_items
                if search_term in item.item_number.casefold()
                or search_term in item.item_description.casefold()
            )

        return Page(
            items=list(filtered_items[offset : offset + limit]),
            total=len(filtered_items),
            limit=limit,
            offset=offset,
        )


@lru_cache(maxsize=1)
def get_item_source() -> ItemSource:
    """Return the process-wide mock item source."""

    return FusionMockItemSource()
