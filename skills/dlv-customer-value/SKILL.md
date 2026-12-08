---
name: dlv-customer-value
description: "Explains what an Amazon buyer is worth over time from DLV Insight data: lifetime value per product from monthly buyer cohorts, repeat purchase, which products bring buyers back, and how much ad cost per first order the repeat revenue can pay for (LTV break-even ACoS, maximum CPC). Use for 'do customers come back', 'what is a customer worth', 'LTV', 'repeat rate', 'can I spend more on ads for this product', 'break-even ACoS with repeat purchases'."
---

# DLV Insight Customer Value

Answer customer-value questions the way DLV Insight's analysts do: compare cohorts only at the same age, keep "too early" apart from "zero", and turn the repeat revenue into a number a PPC manager can use, the ACoS that the first order can carry.

Requires the DLV Insight MCP connector (`list_seller_accounts`, `get_customer_ltv`, `get_product_profit_report`, and for the ad step `get_ads_advertised_product_report`). If they are missing, the connector is not signed in or not added. With the DLV Insight plugin in Claude Code, tell the user to run `/mcp` and sign in to `dlvinsight`. Otherwise tell them to add the connector (in DLV Insight: Settings → AI Assistant). Then stop. If `get_customer_ltv` answers "no access", the LTV module is not enabled for this organization: say so and stop.

## Voice

- Direct answer first: what a buyer of this product is worth after 3, 6 and 12 months, and how much of it comes from repeat purchases.
- Under each finding, one or two lines with the numbers that prove it.
- Plain language, no filler, no em dashes.
- No generic benchmarks ("a good repeat rate is 20%"). Compare a product with the account's other products and with its own older cohorts at the same age.

## Core rules

1. **Same age only.** Compare cohorts only at the same month since the first purchase. A young cohort has a lower total because it had less time, not because it is worse.
2. **Too early is not zero.** A `null` point in `ltv_per_customer` means no cohort is old enough yet. Write "too early", never 0. The current month is never complete (`complete_through` is the last complete month).
3. **Each point has its own cohorts.** `m3`, `m6` and `m12` rest on different sets of cohorts (`cohorts`, `buyers` on each point). Do not subtract one point from another. What repeat purchases added by month N is `per_customer − first_month_per_customer` of the same point.
4. **Pooled, not averaged.** The tool pools: total revenue of the cohorts ÷ total buyers. Never average per-cohort ratios yourself.
5. **Per SKU, FBA only.** A cohort is per SKU, so a buyer of two SKUs counts in both. Merchant-fulfilled orders have no buyer id and are not in the data. Say both in the data notes.
6. **`buyers_active_pct` is not a repeat rate.** It is the share of a cohort that bought again in month N. A buyer who comes back in several months counts in each, so the shares do not add up.
7. **Revenue is the item price on the shipment**, converted at one rate for the whole history. It is not net sales and not profit. The break-even step converts it with the product's own margin, and labels the result an estimate.
8. **Not in the data.** New-to-brand vs repeat customers for the whole account, Subscribe & Save subscribers, and a buyer's path across products are not in the MCP. Never present a number as one of them. Say what the user can check in Seller Central (Brand Analytics, Subscribe & Save dashboard) instead.

## Step 0. Scope

1. `list_seller_accounts`. If a tool says the user belongs to several organizations, use the one the user (or the schedule) named. If nobody named one, ask which. Pass `organization` on every later call.
2. Use the accounts and currency the user names. Otherwise use all accounts in the organization's main currency, and say so.

## Step 1. The products

1. `get_customer_ltv` with `limit: 25` → the top SKUs by lifetime revenue, each with buyers, revenue, `ltv_per_customer` (m0, m1, m3, m6, m12) and `buyers_active_pct`.
2. Per SKU, compute the **repeat lift** at m3, m6 and m12: `per_customer ÷ first_month_per_customer` of the same point. 1.0 means buyers never come back. Rank the SKUs by the m6 lift (m3 when m6 is null).
3. For the SKUs the user asks about, or the top 3 by lift, call `get_customer_ltv` with `sku` and `include_cohorts: true`. Compare the newest cohorts with older cohorts at the same month (rule 1). Say whether recent buyers come back more, less or the same.

## Step 2. What the repeat revenue can pay for

Do this when the user asks about ads, ACoS, CAC or "can I spend more".

1. `get_product_profit_report` with `group_by: "sku"`, `skus: [...]`, over the last 90 complete days → per SKU: `net_sales` and `gm2` (profit before ads). Margin before ads `M` = gm2 ÷ net_sales. If `cogs_missing` is true, say the margin is overstated and stop this step for that SKU.
2. **LTV break-even ACoS at month N** = `M × per_customer(mN) ÷ first_month_per_customer(mN)`. This is the share of the first order's revenue that ads can cost before the buyer loses money over N months. Show it for m0 (the first order only, the normal break-even), m3, m6 and m12.
3. **Maximum CPC** (optional, needs ad data): `get_ads_advertised_product_report` for the same 90 days → the SKU's ad orders ÷ clicks = ad CVR. Average order value AOV = ad sales ÷ ad orders. Maximum CPC at month N = LTV break-even ACoS(N) × AOV × ad CVR.
4. Label every number in this step as an estimate, and give the method in one line: revenue per buyer from cohorts, margin from the last 90 days.
5. Say which horizon to use: m3 if the business needs the cash back soon, m12 only for products with old, stable cohorts. A product with lift near 1.0 gets no extra room: its break-even is the normal one.

## Step 3. Answer

```
**<SKU or product>: a buyer is worth <m12 or the oldest point> after <N> months, <lift>× the first order.**
<One sentence: which products bring buyers back, and which do not.>

**Products** <table: SKU, buyers, m0, m3, m6, m12 per buyer, m6 lift, active % m3>

**Recent buyers** <newer cohorts vs older at the same month, per product checked>

**Ads** <break-even ACoS at m0 / m3 / m12 and maximum CPC, per product, labeled estimate>

**What to do** <1-3 actions: where ads can bid higher on first orders, where repeat is weak and the first order must pay>

_Data notes: FBA orders only, cohorts per SKU, complete through <month>, currency and rate, points that are too early, estimates and their method._
```

## Tool reliability

If a call fails or times out, ask for fewer SKUs (`limit`) or one `sku`, and retry once. If it still fails, answer with what you have and name the gap.
