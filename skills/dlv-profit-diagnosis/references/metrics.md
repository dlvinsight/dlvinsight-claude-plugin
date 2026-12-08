# get_profit_summary: fields, signs, waterfall

## Response shape

```json
{
  "organization": "…",
  "period": { "from": "2026-08-01", "to": "2026-08-31", "label": "last-month", "timezone": "America/Los_Angeles", "currency": "USD" },
  "headline": { "net_sales": 0, "net_profit": 0, "units_sold": 0, "units_refunded": 0, "orders": 0 },
  "margins":  { "gm1": 0, "gm2": 0, "gm3": 0 },
  "costs": {
    "cost_of_goods": 0,          // POSITIVE
    "amazon_fees_total": 0,      // NEGATIVE: all Amazon fees, a superset of the four lines below
    "fba_fees": 0,               // NEGATIVE
    "referral_fees": 0,          // NEGATIVE
    "storage_fees": 0,           // NEGATIVE
    "other_fees": 0,             // NEGATIVE: removals, disposals, inbound placement, clawbacks
    "advertising_fees": 0,       // NEGATIVE: all ad types (SP, SB, SBV, SD)
    "promotions": 0,             // POSITIVE: seller-funded discounts, ex-VAT
    "refunds": 0                 // NEGATIVE
  },
  "data_quality": { "pct_units_with_cogs": 0, "pct_fees_exact": 0 },
  "notes": ["…"]
}
```

All money is ex-VAT, in `period.currency`. `null` = no data, never zero.

## The waterfall

```
Net sales                     headline.net_sales (ex-VAT, before promotions)
  − COGS                      costs.cost_of_goods
  = GM1  product margin       margins.gm1          (see GM1 adjustment below)
  + refunds                   costs.refunds          (negative)
  + Amazon fees               costs.amazon_fees_total (negative)
  − promotions                costs.promotions       (positive)
  = GM2  channel margin       margins.gm2          (reconciles exactly)
  + advertising               costs.advertising_fees (negative)
  + other income              not itemized: gm3 − gm2 − advertising_fees
  = GM3 = net_profit          margins.gm3 == headline.net_profit
```

Checked against production output:
- `gm2 = gm1 + refunds + amazon_fees_total − promotions` closes to the cent.
- `net_profit == gm3`. Indirect expenses are not deducted in the MCP.

Three residuals the MCP does not itemize; always compute and show them:
- **GM1 adjustment** = `gm1 − (net_sales − cost_of_goods)`. Nonzero in practice (COGS credits and adjustments inside GM1).
- **Unitemized Amazon fees** = `amazon_fees_total − (fba + referral + storage + other)`. Long-term storage, shipping labels and similar.
- **Other income** = `gm3 − gm2 − advertising_fees`. Reimbursements and adjustments.

## Derived ratios

| Ratio | Formula |
|---|---|
| Net margin | net_profit / net_sales |
| GM1 / GM2 / GM3 margin | gmN / net_sales |
| Average price | net_sales / units_sold |
| Refund rate ($) | abs(refunds) / net_sales |
| Refund rate (units) | units_refunded / units_sold |
| COGS % | cost_of_goods / net_sales |
| FBA % / referral % / storage % | abs(fee) / net_sales |
| TACOS | abs(advertising_fees) / net_sales |
| Promotions % | promotions / net_sales |
| ROI | net_profit / cost_of_goods |

Always use `net_sales` as the denominator.

## Bridge math

Effect of a cost line on profit between two periods = −(|cost now| − |cost before|). A cost that grew is a negative effect.

Split of the net sales change:
- volume effect = (units_now − units_before) × price_before
- price effect = (price_now − price_before) × units_now

For "what would profit have been at the old margin": expected = net_sales_now × margin_before; the gap to actual is the margin effect.

## Ads tools (context for profit)

- `get_ads_summary`: `headline.spend`, `headline.sales`, `acos`, `roas`, plus `by_type` for sp, sb, sbv (video), sd. Spend here equals `advertising_fees` in the P&L within rounding.
- `get_ads_trend`: one row per day, week or month with spend, sales, ACOS, ROAS, CTR, CVR, CPC.
- Ad sales use **7-day attribution**.
- Organic sales ≈ net_sales − ad sales. Only an approximation: ad sales include halo (other products bought after the click; see `same_sku_sales`) and are VAT-inclusive in some marketplaces.
