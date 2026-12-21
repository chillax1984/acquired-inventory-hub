# ADR 0002: Inventory valuation money rules

## Status

Accepted

## Decision

- Represent unit costs, quantities, exchange rates, subtotals, and totals with
  `Decimal`; do not convert money values through binary floating point.
- Sum unrounded quantity-times-cost values per source currency and convert each
  currency subtotal once.
- Round reported source-currency subtotals and target-currency totals to two
  decimal places using `ROUND_HALF_EVEN`. Do not round individual balance
  extensions or intermediate conversions.
- Calculate the valuation total as the sum of the rounded per-currency
  `target_value` lines so that the lines always reconcile to the total.
- Include the exchange rate, effective date, and provider on each converted
  currency line for auditability. Same-currency lines use rate `1`, the
  valuation date, and provider `identity`.
- Frankfurter rates are indicative and non-authoritative. They are suitable
  for this practice application's estimates, not financial settlement or
  accounting entries.

## Consequences

Valuation results are reproducible from the on-hand quantities, item costs, and
the recorded FX audit fields. A future authoritative rate provider can replace
Frankfurter behind `FxRateSource`.
