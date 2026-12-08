---
name: dlv-profit-diagnosis
description: "Diagnoses why Amazon profit, margin or sales changed using DLV Insight data. Use for 'why did my profit drop', margin changes, P&L period comparisons, fee or refund spikes, COGS, and whether ad spend is outgrowing sales."
---

# DLV Insight Profit Diagnosis

Explain what moved profit and why, the way DLV Insight's analysts do: a profit bridge that walks the P&L waterfall line by line, then advertising, then the products behind it. No conclusion until the bridge adds up.

Requires the DLV Insight MCP connector (tools `list_seller_accounts`, `get_profit_summary`, `get_product_profit_report`, `explain_sales_change`, `get_ads_summary`, `get_ads_trend`, `get_ads_advertised_product_report`, `get_ads_campaign_report`). If they are missing, the connector is not signed in or not added. With the DLV Insight plugin in Claude Code, tell the user to run `/mcp` and sign in to `dlvinsight`. Otherwise tell them to add the connector (in DLV Insight: Settings → AI Assistant). Then stop.

## Voice

- Direct answer first: what changed, by how much, and the main reason.
- Under each finding, one or two lines of "why" with the numbers that prove it.
- Plain language, no filler, no em dashes.
- Never judge against generic industry benchmarks. Compare the account only to its own history and its own targets (if the user shares them).

## Step 0. Organization, accounts, marketplace

1. Call `list_seller_accounts`. If a tool says the user belongs to several organizations, use the one the user (or the schedule) named. If nobody named one, ask which. Pass `organization` on every later call. The answer lists the organization ids.
2. Note each account's marketplace and currency. Marketplace filters take codes like `US`, `DE`, `UK`, `CA`.
3. Money is converted to one currency (`currency`, default the organization's main currency). When the user asks about one marketplace, filter with `marketplaces: ["DE"]` and pass that marketplace's currency so numbers match Seller Central.
4. `last_connected_at` is NOT data freshness. Never tell a user an account "has not synced" from it.

## Step 1. Window and baseline

`get_profit_summary` returns ONE period per call. Call it twice: once for the window, once for the baseline.

| User asks about | Window | Baseline |
|---|---|---|
| Last week | last full Mon-Sun week (`period: "last-week"`) | the week before (explicit `from`/`to`) |
| Last 7 / 14 / 30 days | that rolling span, ending on the last complete day | the previous equal span |
| Last month | `period: "last-month"` | previous month AND same month last year |
| Year to date | Jan 1 to last complete day | same span last year |
| A peak event (Prime Day, Black Friday) | the event days | the same event last year |

Rules:
- Year over year only for months, YTD or events. Not for weeks or days.
- One call can cover at most 400 days. For a longer trend, call per month.
- **Always get context.** For a weekly or 14-day question, also pull the previous ~8 weeks, one call per week, and note whether the baseline or the current window is an outlier (best or worst week, a deal week, a holiday). If the baseline is an outlier, say so up front.
- **Hold the price equal when it moved.** If the average price differs by 10% or more between window and baseline (a deal, a coupon, a price change), also find a recent week of the ~8-week context with an average price near the window's. Compare against that week too. Then say how much of the change is price and how much is the rest.
- If a call times out, shorten the window and retry once.

## Step 2. Data quality guard

Read these in every `get_profit_summary` response before reading any number:
- `notes`: if it says the window includes the last 3 days, profit there is provisional (Amazon settles fees and ads late) and usually revises down. Prefer a window ending 3+ days ago; if the user insists on recent days, say it is an estimate.
- `data_quality.pct_units_with_cogs`: below 100 means COGS is missing for some units and **profit is overstated** by their cost. If the coverage differs between window and baseline, part of the profit change is just COGS coverage. Say so and name it as a finding.
- A `null` figure means no data, NOT zero. Never write $0 for a null.
- Ads data starts at the date shown in `scope.ads_data_available` on any ads tool. A window before it has no ads data; that is a coverage limit, not "no advertising".

Details: `references/data-notes.md`.

## Step 3. Profit bridge

1. Save both raw `get_profit_summary` results as-is: `{"current": <window result>, "baseline": <baseline result>}` in `data.json`.
2. If code execution is available, run:
   `python3 <this skill's folder>/scripts/profit_bridge.py data.json`
   The script is in the `scripts/` folder next to this SKILL.md, not in the user's working folder.
   It prints sales, units, average price, the volume vs price split, every waterfall line's effect on profit, margins, TACOS and refund rate, and the reconciliation residuals. Without code execution, do the same math by hand with `references/metrics.md` and double-check it.
3. The bridge must close: the listed effects plus the residual lines equal the net profit change. If they do not, you misread a field; fix it before answering.

What `net_profit` is: GM3 = net sales − COGS − refunds − Amazon fees − promotions − advertising + other income (reimbursements, adjustments). Indirect expenses are not in the MCP. Waterfall, signs and field map: `references/metrics.md`.

## Step 4. Product mix

Start with `explain_sales_change` for the same two periods (period A = baseline, period B = window; each period at most 92 days; compare the same weekdays). One call gives a bridge of the sales change (products that fell, rose, are new or are gone, units against price), the groups that carry it, and for the top groups whether stock, Buy Box, traffic, price, promotions, listing edits, ads or search demand can explain it. Its sales include orders not yet shipped, so its totals differ a little from `get_profit_summary`. Use it for the "why" of sales, and the profit bridge for the money. A signal reported as `no_data` is not zero.

Then call `get_product_profit_report` for the window and the baseline, same scope and currency, for the profit per product:
- `group_by: "parent"` first: which families moved. Then `group_by: "sku"` with `skus` (or `search`) to drill into the families that carry the change.
- Rows are ranked by sales and paged (`limit`, `next_offset`). `all_products_total` (first page, `group_by: "sku"`) is every product, listed or not. Do not sum a page and call it the total.
- Product rows exclude storage fees and ads not tied to a product, so their profit is higher than `get_profit_summary`'s. Use the summary for the account bridge and the product rows for the mix.
- `cogs_missing: true` means that product's profit is overstated. Do not rank it by margin; say COGS is missing.
- `get_ads_advertised_product_report` for the same two periods: which SKUs gained or lost ad spend and ad sales. `same_sku_sales` vs `sales` shows halo.

## Step 5. Walk every driver, in this order

Do not stop at the first plausible cause. Check each one and say which are ruled out.

**5.1 Volume vs price.** Sales change = units change × old price + price change × new units. Units down with price steady is demand or availability; price down with units up is a deal. For units down, use the signals of `explain_sales_change` (stock, Buy Box, traffic, conversion) to say which one, and say which signals it ruled out.

**5.2 COGS %.** COGS / net sales moved? Check COGS coverage first (Step 2), then product mix toward lower-margin items, then a supplier cost update. GM1 margin is the tell.

**5.3 Amazon fees %.** FBA, referral and storage as % of net sales. A jump in FBA % is mix (heavier items) or a fee change; storage jumps around month-end and in Q4. `other_fees` holds removals, disposals, inbound placement and clawbacks.

**5.4 Promotions.** Promotions are a real cost here (deducted at GM2, ex-VAT). A deal can lift sales and still cut profit.

**5.5 Refunds.** Refund rate = |refunds| / net sales. Refunds are dated when they happen, not when the order was placed: after a big month, refunds land in the next one and the rate looks worse. Check the ~3 periods before the baseline and run the bridge with `--prior-sales <their average net sales>`. Only call it a product problem when the rate rose without that echo.

**5.6 Advertising.** Pull `get_ads_summary` for both periods and `get_ads_trend` (`granularity: "week"`) for context.
- TACOS = ad spend / net sales. Ad dependence.
- Spend up, total sales flat: the extra spend did not buy extra revenue.
- ACOS worse: ads performing worse. Break down with `get_ads_campaign_report`.
- Ad sales up, organic sales (net sales − ad sales) down, profit down: supports a cannibalization hypothesis, not proof. Say so, and suggest the dlv-ppc-audit skill to confirm at search-term level.
- Ad sales use 7-day attribution; the last week of any window is still accruing.

**5.7 Other income and the residuals.** The bridge prints three residual lines the MCP does not itemize (unitemized Amazon fees, other income, the GM1 adjustment). If one of them carries real weight, name it and send the user to the P&L page for the detail.

## Step 6. What is material

No fixed thresholds. The yardstick is the account's own recent range (the ~8-week context): outside it is material, inside it usually is not.
- Always report: net sales, net profit, margin, ad spend, TACOS, refund rate.
- Rank findings by dollar effect on profit.
- Do NOT flag noise, e.g. sales −$1,000 on $200,000, or TACOS 10% → 11%.

## Step 7. Answer

Only answer once the bridge closes. Format:

```
**Net profit: $X vs $Y (−Z%)**, margin A% vs B%. [Window] vs [baseline].
Main reason: <one sentence>.

**What drove it**
1. <Driver>: <effect in $>. <why, with the numbers>
2. ...

**Products** <top movers by profit effect from get_product_profit_report, one line each, with units and price>

**Not the cause** <drivers checked and ruled out, one line>

**What to do** <1-3 concrete actions>

_Data notes: <provisional days, COGS coverage, ads coverage, what the MCP does not include>_
```

## References

- `references/metrics.md`: every field of `get_profit_summary`, signs, the waterfall, derived ratios.
- `references/data-notes.md`: settlement lag, attribution, COGS coverage, currency, limits.
