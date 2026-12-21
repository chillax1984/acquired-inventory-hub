"""Inventory valuation domain logic and response models."""

from datetime import date
from decimal import ROUND_HALF_EVEN, Decimal

from pydantic import BaseModel

from src.domain.fx import (
    CurrencyCode,
    FxRateSource,
    normalize_currency_code,
)
from src.domain.items import Item, ItemSource
from src.domain.onhand import OnhandSource

_PAGE_SIZE = 100
_CENT = Decimal("0.01")


class ValuationLine(BaseModel):
    """A source-currency subtotal and its target-currency conversion."""

    source_currency: CurrencyCode
    source_value: Decimal
    rate: Decimal
    as_of: date
    provider: str
    target_value: Decimal


class Valuation(BaseModel):
    """An inventory valuation in the requested target currency."""

    org: str
    currency: CurrencyCode
    total: Decimal
    item_count: int
    unmatched_onhand_rows: int
    lines: list[ValuationLine]


def _items_for_org(items: ItemSource, org: str) -> list[Item]:
    page = items.search(org=org, q=None, limit=_PAGE_SIZE, offset=0)
    all_items = list(page.items)
    offset = _PAGE_SIZE
    while offset < page.total:
        page = items.search(org=org, q=None, limit=_PAGE_SIZE, offset=offset)
        all_items.extend(page.items)
        offset += _PAGE_SIZE
    return all_items


async def value_inventory(
    org: str,
    target_currency: str,
    items: ItemSource,
    onhand: OnhandSource,
    fx: FxRateSource,
    valuation_date: date,
) -> Valuation:
    """Value on-hand inventory, converting each source currency once."""

    target = normalize_currency_code(target_currency)
    item_by_key = {
        (item.item_number, item.organization_code): item
        for item in _items_for_org(items, org)
    }
    source_values: dict[str, Decimal] = {}
    valued_items: set[tuple[str, str]] = set()
    unmatched_onhand_rows = 0

    for balance in onhand.list_for_org(org):
        key = (balance.item_number, balance.organization_code)
        item = item_by_key.get(key)
        if item is None:
            unmatched_onhand_rows += 1
            continue

        source_currency = normalize_currency_code(item.currency_code)
        source_values[source_currency] = (
            source_values.get(source_currency, Decimal("0"))
            + balance.quantity * item.unit_cost
        )
        valued_items.add(key)

    lines: list[ValuationLine] = []
    for source_currency, source_value in sorted(source_values.items()):
        if source_currency == target:
            rate = Decimal("1")
            as_of = valuation_date
            provider = "identity"
        else:
            fx_rate = await fx.get_rate(source_currency, target)
            rate = fx_rate.rate
            as_of = fx_rate.as_of
            provider = fx_rate.provider

        lines.append(
            ValuationLine(
                source_currency=source_currency,
                source_value=source_value.quantize(
                    _CENT,
                    rounding=ROUND_HALF_EVEN,
                ),
                rate=rate,
                as_of=as_of,
                provider=provider,
                target_value=(source_value * rate).quantize(
                    _CENT,
                    rounding=ROUND_HALF_EVEN,
                ),
            )
        )

    total = sum((line.target_value for line in lines), Decimal("0")).quantize(
        _CENT,
        rounding=ROUND_HALF_EVEN,
    )
    return Valuation(
        org=org,
        currency=target,
        total=total,
        item_count=len(valued_items),
        unmatched_onhand_rows=unmatched_onhand_rows,
        lines=lines,
    )
