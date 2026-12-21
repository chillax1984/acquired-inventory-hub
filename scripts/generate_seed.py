"""Generate deterministic mock Oracle Fusion item collection data."""

import json
import random
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import cast

SEED = 42
ITEM_COUNT = 300
ORGANIZATIONS = ("CRN-DAL", "CRN-ATL", "CRN-PHX")
UOMS = ("Each", "Box", "Kilogram", "Meter")
CURRENCIES = ("USD", "CAD")
PARTS = (
    ("Hex bolt, stainless steel M8 x 30 mm", "Fasteners"),
    ("Deep-groove ball bearing 6204", "Bearings"),
    ("Centrifugal pump seal kit, 25 mm", "Pump Components"),
    ("Polyurethane drive belt, 1200 mm", "Power Transmission"),
    ("Pressure gauge, 0-160 psi", "Instrumentation"),
    ("Welded steel pipe elbow, 2 inch", "Piping"),
    ("Industrial air filter element, 10 micron", "Filtration"),
    ("Conveyor roller, galvanized steel, 500 mm", "Material Handling"),
    ("Brass compression fitting, 12 mm", "Piping"),
    ("Electric motor coupling insert, 28 mm", "Power Transmission"),
    ("Hydraulic cylinder rod seal, 40 mm", "Hydraulics"),
    ("Stainless steel hose clamp, 50-70 mm", "Fasteners"),
)
SEED_PATH = Path(__file__).resolve().parents[1] / "data" / "seed" / "items.json"
ONHAND_SEED_PATH = Path(__file__).resolve().parents[1] / "data" / "seed" / "onhand.json"
START_DATE = datetime(2023, 1, 1, tzinfo=UTC)
SUBINVENTORIES = ("BULK", "PICKING", "STORES")


def generate_items() -> dict[str, object]:
    """Build the deterministic Oracle-style item collection."""

    rng = random.Random(SEED)
    items: list[dict[str, object]] = []
    for item_id in range(1, ITEM_COUNT + 1):
        description, category = rng.choice(PARTS)
        updated_at = START_DATE + timedelta(
            days=rng.randint(0, 1095),
            seconds=rng.randint(0, 86_399),
        )
        cost_cents = rng.randint(125, 250_000)
        items.append(
            {
                "ItemId": item_id,
                "ItemNumber": f"CRN-{item_id:06d}",
                "ItemDescription": description,
                "OrganizationCode": rng.choice(ORGANIZATIONS),
                "ItemStatusValue": "Inactive" if rng.random() < 0.1 else "Active",
                "PrimaryUOMValue": rng.choice(UOMS),
                "ItemCategory": category,
                "UnitCost": str(Decimal(cost_cents).scaleb(-2)),
                "CurrencyCode": rng.choice(CURRENCIES),
                "LastUpdateDate": updated_at.isoformat().replace("+00:00", "Z"),
            }
        )

    return {
        "items": items,
        "count": ITEM_COUNT,
        "hasMore": False,
        "limit": ITEM_COUNT,
        "offset": 0,
        "links": [],
    }


def generate_onhand(item_data: dict[str, object]) -> dict[str, object]:
    """Build deterministic Oracle-style on-hand balance data."""

    rng = random.Random(SEED + 1)
    seed_items = cast(list[dict[str, object]], item_data["items"])
    balances: list[dict[str, object]] = []
    for item in seed_items:
        subinventory_count = rng.randint(1, 3)
        subinventories = rng.sample(SUBINVENTORIES, subinventory_count)
        for subinventory in subinventories:
            quantity = Decimal(rng.randint(0, 100_000)).scaleb(-2)
            balances.append(
                {
                    "ItemNumber": item["ItemNumber"],
                    "OrganizationCode": item["OrganizationCode"],
                    "SubinventoryCode": subinventory,
                    "PrimaryOnhandQuantity": str(quantity),
                }
            )

    balances.extend(
        [
            {
                "ItemNumber": "CRN-999990",
                "OrganizationCode": "CRN-DAL",
                "SubinventoryCode": "BULK",
                "PrimaryOnhandQuantity": "12.50",
            },
            {
                "ItemNumber": "CRN-999991",
                "OrganizationCode": "CRN-DAL",
                "SubinventoryCode": "PICKING",
                "PrimaryOnhandQuantity": "4.00",
            },
            {
                "ItemNumber": "CRN-999992",
                "OrganizationCode": "CRN-DAL",
                "SubinventoryCode": "STORES",
                "PrimaryOnhandQuantity": "0.75",
            },
        ]
    )

    return {
        "items": balances,
        "count": len(balances),
        "hasMore": False,
        "limit": len(balances),
        "offset": 0,
        "links": [],
    }


def main() -> None:
    """Write the generated collection to the seed data directory."""

    SEED_PATH.parent.mkdir(parents=True, exist_ok=True)
    item_data = generate_items()
    SEED_PATH.write_text(
        json.dumps(item_data, indent=2) + "\n",
        encoding="utf-8",
    )
    ONHAND_SEED_PATH.write_text(
        json.dumps(generate_onhand(item_data), indent=2) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
