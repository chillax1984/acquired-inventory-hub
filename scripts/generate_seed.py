"""Generate deterministic mock Oracle Fusion item collection data."""

import json
import random
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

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
START_DATE = datetime(2023, 1, 1, tzinfo=UTC)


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


def main() -> None:
    """Write the generated collection to the seed data directory."""

    SEED_PATH.parent.mkdir(parents=True, exist_ok=True)
    SEED_PATH.write_text(
        json.dumps(generate_items(), indent=2) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
