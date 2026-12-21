"""Tests for inventory valuation domain logic."""

from datetime import date
from decimal import Decimal

import pytest

from src.adapters.fusion_mock import FusionMockItemSource
from src.adapters.fusion_mock_onhand import FusionMockOnhandSource
from src.domain.fx import FxRate, InvalidCurrencyError
from src.domain.items import Item, Page
from src.domain.onhand import OnhandBalance
from src.domain.valuation import value_inventory

VALUATION_DATE = date(2026, 12, 21)


class FakeItemSource:
    """In-memory item source for valuation tests."""

    def __init__(self, items: list[Item]) -> None:
        self.items = items
        self.offsets: list[int] = []

    def search(
        self,
        org: str | None,
        q: str | None,
        limit: int,
        offset: int,
    ) -> Page[Item]:
        self.offsets.append(offset)
        filtered = [item for item in self.items if item.organization_code == org]
        return Page(
            items=filtered[offset : offset + limit],
            total=len(filtered),
            limit=limit,
            offset=offset,
        )


class FakeOnhandSource:
    """In-memory on-hand source for valuation tests."""

    def __init__(self, balances: list[OnhandBalance]) -> None:
        self.balances = balances

    def list_for_org(self, org: str) -> list[OnhandBalance]:
        return self.balances


class FakeFxSource:
    """In-memory exchange-rate source that records lookups."""

    def __init__(self, rate: Decimal = Decimal("0.75")) -> None:
        self.calls: list[tuple[str, str]] = []
        self.rate = rate

    async def get_rate(self, base: str, quote: str) -> FxRate:
        self.calls.append((base, quote))
        return FxRate(
            base=base,
            quote=quote,
            rate=self.rate,
            as_of=date(2026, 12, 20),
            provider="test",
        )


def make_item(item_number: str, currency: str, unit_cost: str) -> Item:
    return Item(
        item_id=int(item_number[-2:]) if item_number[-2:].isdigit() else 1,
        item_number=item_number,
        item_description="test",
        organization_code="ORG",
        status="Active",
        uom="Each",
        item_category="test",
        unit_cost=Decimal(unit_cost),
        currency_code=currency,
        last_update_date="2026-01-01T00:00:00Z",
    )


def make_balance(
    item_number: str,
    quantity: str,
    org: str = "ORG",
    subinventory: str = "BULK",
) -> OnhandBalance:
    return OnhandBalance(
        item_number=item_number,
        organization_code=org,
        subinventory=subinventory,
        quantity=Decimal(quantity),
    )


@pytest.mark.asyncio
async def test_values_items_and_converts_each_currency_subtotal_once() -> None:
    """A hand-calculated valuation joins by item and organization."""

    item_source = FakeItemSource(
        [
            make_item("SKU-01", "USD", "2.50"),
            make_item("SKU-02", "CAD", "3.00"),
        ]
    )
    onhand_source = FakeOnhandSource(
        [
            make_balance("SKU-01", "1.00", subinventory="BULK"),
            make_balance("SKU-01", "2.00", subinventory="PICKING"),
            make_balance("SKU-02", "2.00"),
            make_balance("SKU-XX", "100.00"),
            make_balance("SKU-01", "100.00", org="OTHER"),
        ]
    )
    fx_source = FakeFxSource()

    result = await value_inventory(
        "ORG",
        "usd",
        item_source,
        onhand_source,
        fx_source,
        VALUATION_DATE,
    )

    assert result.org == "ORG"
    assert result.currency == "USD"
    assert result.total == Decimal("12.00")
    assert result.item_count == 2
    assert result.unmatched_onhand_rows == 2
    assert fx_source.calls == [("CAD", "USD")]
    cad_line = result.lines[0]
    usd_line = result.lines[1]
    assert cad_line.source_currency == "CAD"
    assert cad_line.source_value == Decimal("6.00")
    assert cad_line.rate == Decimal("0.75")
    assert cad_line.target_value == Decimal("4.50")
    assert cad_line.as_of == date(2026, 12, 20)
    assert cad_line.provider == "test"
    assert usd_line.source_value == Decimal("7.50")
    assert usd_line.rate == Decimal("1")
    assert usd_line.target_value == Decimal("7.50")
    assert usd_line.as_of == VALUATION_DATE
    assert usd_line.provider == "identity"


@pytest.mark.asyncio
async def test_same_currency_valuation_makes_no_fx_calls() -> None:
    """An all-identity valuation does not call the FX source."""

    item_source = FakeItemSource([make_item("SKU-01", "USD", "1.25")])
    onhand_source = FakeOnhandSource([make_balance("SKU-01", "2")])
    fx_source = FakeFxSource()

    result = await value_inventory(
        "ORG",
        "USD",
        item_source,
        onhand_source,
        fx_source,
        VALUATION_DATE,
    )

    assert result.total == Decimal("2.50")
    assert result.lines[0].rate == Decimal("1")
    assert result.lines[0].provider == "identity"
    assert fx_source.calls == []


@pytest.mark.asyncio
async def test_rounds_only_final_totals_with_half_even() -> None:
    """Intermediate money stays exact until final source and target totals."""

    item_source = FakeItemSource([make_item("SKU-01", "CAD", "1.005")])
    onhand_source = FakeOnhandSource([make_balance("SKU-01", "1")])
    fx_source = FakeFxSource(rate=Decimal("1"))

    result = await value_inventory(
        "ORG",
        "USD",
        item_source,
        onhand_source,
        fx_source,
        VALUATION_DATE,
    )

    assert result.lines[0].source_value == Decimal("1.00")
    assert result.lines[0].target_value == Decimal("1.00")
    assert result.total == Decimal("1.00")


@pytest.mark.asyncio
async def test_valuation_pages_through_all_items() -> None:
    """Item lookup continues when the inventory exceeds one page."""

    item_source = FakeItemSource(
        [make_item(f"SKU-{index:02}", "USD", "1") for index in range(101)]
    )
    onhand_source = FakeOnhandSource(
        [make_balance(f"SKU-{index:02}", "0") for index in range(101)]
    )
    result = await value_inventory(
        "ORG",
        "USD",
        item_source,
        onhand_source,
        FakeFxSource(),
        VALUATION_DATE,
    )

    assert result.item_count == 101
    assert result.total == Decimal("0.00")
    assert item_source.offsets == [0, 100]


@pytest.mark.asyncio
async def test_empty_organization_has_zero_total_and_no_lines() -> None:
    """An organization without items returns a zero valuation."""

    result = await value_inventory(
        "ORG",
        "USD",
        FakeItemSource([]),
        FakeOnhandSource([]),
        FakeFxSource(),
        VALUATION_DATE,
    )

    assert result.total == Decimal("0.00")
    assert result.item_count == 0
    assert result.lines == []


@pytest.mark.asyncio
async def test_invalid_target_currency_fails_before_sources_are_read() -> None:
    """Invalid valuation currency is rejected before inventory lookup."""

    item_source = FakeItemSource([])

    with pytest.raises(InvalidCurrencyError, match="Invalid currency code"):
        await value_inventory(
            "ORG",
            "US",
            item_source,
            FakeOnhandSource([]),
            FakeFxSource(),
            VALUATION_DATE,
        )

    assert item_source.offsets == []


@pytest.mark.asyncio
async def test_generated_seed_orphans_are_reported_for_the_organization() -> None:
    """Deliberate on-hand seed orphans appear in the unmatched-row count."""

    result = await value_inventory(
        "CRN-DAL",
        "USD",
        FusionMockItemSource(),
        FusionMockOnhandSource(),
        FakeFxSource(),
        VALUATION_DATE,
    )

    assert result.unmatched_onhand_rows == 3
