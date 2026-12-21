"""Mock adapter for Oracle Fusion-style seed on-hand data."""

import json
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from typing import TypedDict, cast

from src.domain.onhand import OnhandBalance, OnhandSource

SEED_PATH = Path(__file__).resolve().parents[2] / "data" / "seed" / "onhand.json"


class FusionOnhandBalance(TypedDict):
    """Fusion REST on-hand resource shape used in the seed collection."""

    ItemNumber: str
    OrganizationCode: str
    SubinventoryCode: str
    PrimaryOnhandQuantity: str


class FusionOnhandCollection(TypedDict):
    """Fusion REST collection containing on-hand resources."""

    items: list[FusionOnhandBalance]


class FusionMockOnhandSource:
    """On-hand source backed by the local mock Fusion collection."""

    def __init__(self, seed_path: Path = SEED_PATH) -> None:
        """Load and normalize the seed collection once."""

        payload = cast(
            FusionOnhandCollection,
            json.loads(seed_path.read_text(encoding="utf-8")),
        )
        self._balances = tuple(self._map_balance(row) for row in payload["items"])

    @staticmethod
    def _map_balance(row: FusionOnhandBalance) -> OnhandBalance:
        """Map Fusion field names to the normalized domain model."""

        return OnhandBalance(
            item_number=row["ItemNumber"],
            organization_code=row["OrganizationCode"],
            subinventory=row["SubinventoryCode"],
            quantity=Decimal(row["PrimaryOnhandQuantity"]),
        )

    def list_for_org(self, org: str) -> list[OnhandBalance]:
        """Return on-hand balances for one organization."""

        return [
            balance for balance in self._balances if balance.organization_code == org
        ]


@lru_cache(maxsize=1)
def get_onhand_source() -> OnhandSource:
    """Return the process-wide mock on-hand source."""

    return FusionMockOnhandSource()
