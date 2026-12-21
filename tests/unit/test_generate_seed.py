"""Tests for deterministic mock seed generation."""

import json
from decimal import Decimal
from pathlib import Path
from typing import cast

from scripts.generate_seed import generate_items, generate_onhand

ROOT = Path(__file__).resolve().parents[2]


def test_item_seed_remains_byte_for_byte_unchanged() -> None:
    """The item generator preserves the existing checked-in seed bytes."""

    current = (ROOT / "data" / "seed" / "items.json").read_bytes()
    generated = (json.dumps(generate_items(), indent=2) + "\n").encode()

    assert generated == current


def test_onhand_seed_is_deterministic_and_has_one_to_three_rows_per_item() -> None:
    """On-hand output is deterministic and quantities are decimal strings."""

    item_data = generate_items()
    first = generate_onhand(item_data)
    second = generate_onhand(item_data)
    item_rows = cast(list[dict[str, object]], item_data["items"])
    balance_rows = cast(list[dict[str, object]], first["items"])
    item_keys = {
        (str(row["ItemNumber"]), str(row["OrganizationCode"])) for row in item_rows
    }
    counts: dict[str, int] = {}
    orphan_rows: list[dict[str, object]] = []

    assert first == second
    assert len(balance_rows) == first["count"]
    for row in balance_rows:
        item_number = str(row["ItemNumber"])
        key = (item_number, str(row["OrganizationCode"]))
        if key not in item_keys:
            orphan_rows.append(row)
        else:
            counts[item_number] = counts.get(item_number, 0) + 1
        quantity = row["PrimaryOnhandQuantity"]
        assert isinstance(quantity, str)
        assert Decimal(quantity) >= 0

    assert len(counts) == len(item_rows)
    assert all(1 <= count <= 3 for count in counts.values())
    assert {row["ItemNumber"] for row in orphan_rows} == {
        "CRN-999990",
        "CRN-999991",
        "CRN-999992",
    }
    assert all(row["OrganizationCode"] == "CRN-DAL" for row in orphan_rows)
