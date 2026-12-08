# Data notes: freshness, coverage, limits

## Where the numbers come from

Settled Amazon Finance API transactions plus Orders, per order date, the same source as DLV Insight's Profit & Loss page. Fees are the actual charges once Amazon posts them (`pct_fees_exact` shows how many are final).

## Lags

| Source | Lag | What to do |
|---|---|---|
| Fees, ads cost in the P&L | ~3 days | Treat a window touching the last 3 days as provisional; the tool adds a note. |
| Ad attributed sales | 7 days (7-day attribution) | ACOS looks worse and ROAS better for the last week. Spend is final. |
| Refunds | dated when refunded | Refunds from an earlier big month land later. |

Presets such as `last-week` or `today` are resolved in the organization's main marketplace time zone (`period.timezone`). Pass `timezone` to override.

## COGS coverage

`pct_units_with_cogs < 100` means some units sold have no cost of goods on file. Their COGS counts as 0, so profit is overstated. Tell the user to fill costs on the Products / COGS page. When coverage differs between two periods, the comparison is partly an artifact.

## Currency

Every call converts to one currency (default: the organization's main currency; override with `currency`). Multi-marketplace totals mix exchange rates. For one marketplace, filter it and pass its own currency.

## Ads coverage

Every ads tool returns `scope.ads_data_available` (first and last ingested date). Before that date there is no ads data. That is a coverage limit, not zero spend. Never conclude an account "never synced".

## Limits

- One call covers at most 400 days.
- A call can time out on very wide windows; shorten and retry.
- Each call returns one period; there is no built-in comparison.
- Product rows (`get_product_profit_report`) exclude storage fees and ads not tied to a product, so they sum to more profit than `get_profit_summary`.
- Not in the MCP today: sessions and conversion, inventory, single orders, indirect expenses. Point the user to the matching DLV Insight page.

## Why DLV can differ from Seller Central or Sellerboard

- Sales are ex-VAT. Seller Central EU shows VAT-inclusive.
- Promotions are a cost at GM2 (Sellerboard does not deduct coupon funding the same way).
- DLV dates by order date; settlement reports date by settlement.
