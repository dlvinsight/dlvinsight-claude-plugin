---
name: dlv-anomaly-sweep
description: "Walks the DLV Insight dashboards an operator opens every morning (Business Pulse scorecard and checks, top products, Replenishment coverage and its team views, Buy Box, suppressed listings) and returns only the critical anomalies: what changed or broke, where, how much is at stake, who owns it and what to do. Use for a daily or twice-daily sweep, a scheduled check, \"what is on fire\", \"anything critical today\", \"go through the dashboards\", or before a stand-up."
---

# DLV Insight Anomaly Sweep

Go through the dashboards the way a careful operator would, and come back with a short list of what needs a person today. Most of what the dashboards show is chronic or noise; the value of this sweep is in leaving that out.

Requires the DLV Insight MCP connector (`list_seller_accounts`, `get_daily_scorecard`, `get_scorecard_evidence`, `get_business_check`, `get_top_products`, `get_inventory_coverage`, `get_buy_box_status`, `get_listing_issues`, `get_account_health`). If they are missing, the connector is not signed in or not added. With the DLV Insight plugin in Claude Code, tell the user to run `/mcp` and sign in to `dlvinsight`. Otherwise tell them to add the connector (in DLV Insight: Settings → AI Assistant). Then stop. A tool that answers "no access" is skipped and named in the data notes; the sweep runs on what is left.

## Voice

- Findings first. No preamble, no "here is your report".
- One line per anomaly: where, what, how much, since when, the action, the owner when the scorecard names one.
- Plain language, no filler, no em dashes. Numbers as the tools print them, with their unit and currency.
- Never pad. A quiet day is a two-line answer, and that is a good result.

## Core rules

1. **One call at a time.** The connector rate-limits bursts ("Too many requests. Retry in 1 s"). Call tools sequentially; on that error wait a second and retry once, then skip the step and say so.
2. **Organization.** If a tool says the user belongs to several organizations, use the one the user (or the schedule) named. If nobody named one, ask which. Pass `organization` on every later call. Sweep only the organization that was named or picked.
3. **Small pages.** Answers are large (a scorecard with 5 products per cell is ~50K characters). Use the limits given below; drill into one product or marketplace only when a finding needs proof.
4. **Change over state.** A problem that has looked the same for weeks is not news. Prefer what moved: a scorecard value worse than the previous stored day, a Business Check finding first seen in the last 2 days, a Buy Box lost in the last 48 hours. Mention chronic problems only as a count, unless they got worse.
5. **Rank by money or units at stake**, as the tools report them (`money_at_stake`, revenue at risk, units per day). Never add money across checks or currencies; the tools say when figures overlap.
6. **Every finding carries its evidence**: the tool and the field it came from. Never invent a number, a cause or an owner.
7. **Read-only.** Never change prices, ads, shipments or listings. Say what to do and where; the user acts.

## What is noise (do not report)

- `content_changed_outside_dlv` with `fields: "images"` only: Amazon refreshes images across marketplaces every few days. Title or bullet changes on a top seller ARE reported.
- `no_offer_in` for small marketplaces where the product is not sold on purpose (BE, NL, PL, SE and the like), unless the product sold there in the last 30 days.
- Suppressed listings with `priority: "low"` (no FBA stock and no sales): usually closed or ghost listings. Report their count only if it jumped.
- Business Check findings whose `first_seen` is more than 7 days ago and whose money did not grow. They are the standing to-do list, not today's anomaly.
- Scorecard cells with `status: "partial"`, `"no_source"`, `"late"` or `"missed"`: missing or old data, not a business problem. They go in data notes. A `late` cell (its note gives the input's age) is never judged and never compared with the previous day; a `missed` cell has no value and its `day` is the date nothing was written. Say which columns and dates in the data notes.
- AWD at 0 outside the US: Amazon's AWD API is US-only.

## Step 0. Scope

`list_seller_accounts` → accounts, marketplaces, currencies. Note the time (UTC) and which marketplaces matter (the ones with sales).

## Step 1. Scorecard: what got worse since the day before

Each marketplace column holds its own marketplace day (`column_days`): after the 07:00 UTC write, US and CA hold the day before DE and UK. Name each column's date; never call it "yesterday".

1. `get_daily_scorecard` with `members_per_cell: 0` → each column on its newest stored day (`column_days`).
2. `get_daily_scorecard` with `members_per_cell: 0` and `days_back: 1` → each column on its own day before. Never pass one `day` for this: it puts every column on one date, and a US column would be compared with itself.
3. Compare each (metric, marketplace) cell with the same column one step back. If either side's cell is `late` or `missed` (the newest or the previous day's), do not compare it and flag nothing for it: that column goes in the data notes with its status, date and note. Otherwise flag a cell that got worse: parents OK down, parents OOS up, in-stock rate down, revenue at risk up, shipments stuck up. A goal newly missed (`goal_met` true → false) is always flagged.
4. For the flagged cells only: `get_daily_scorecard` with `members_per_cell: 5` and `marketplaces` = those columns → the products behind them and the cell's `owner`.
5. If a member needs proof (for example "no Buy Box" on a core child), `get_scorecard_evidence` with that marketplace and up to 10 ASINs. Stock and Buy Box there are live, not as of the scorecard day.

## Step 2. Best sellers

`get_top_products` with `limit: 20`. Flag:
- **Short cover where it sells**: a region with `short_cover: true` and `units_per_day` ≥ 1, or `fba_sellable` 0 with sales. If another region holds over 90 days of the same ASIN, say so: it is a transfer, not a purchase.
- **Buy Box lost**: `buy_box.lost_in` not empty.
- **Search slipped**: `top_of_search.dropped: true`.
- **Listing touched**: `content_changed_outside_dlv` with title or bullets in the product's top marketplace, or a `family_changes` entry with `this_child_moved: true`.

## Step 3. Stock: the Replenishment page's lists

Run per region that sells (`region`), `limit: 30`:
1. `get_inventory_coverage` with `view: "replenishment"` → products under 4 weeks of FBA shelf where stock to send exists (AWD or own warehouse). These are misses: the stock is ours, it is just in the wrong place. `summary.on_this_list` is the count; `summary.left_off_the_list` says why the rest are not on it.
2. `get_inventory_coverage` with `view: "ads"` → products about to run out, ranked by 7-day ad spend. Flag spend on `out_of_stock` or `truly_out_of_stock` products: ads paying for a shelf that is empty.
3. `get_inventory_coverage` with `truly_out_of_stock: true` → nothing available, reserved or inbound, and sold before. Flag the ones that also appear in Step 2 or the scorecard.
4. **Region starvation**: from any of these answers, `summary.units.fba_inbound` near 0 while `summary.by_status.out_of_stock + deficit_4w` is large is one finding for the whole region, not one per product.
5. Weekly, or when asked: `view: "slow"` with `sales_band: ["zero"]` → stock on the shelf most of 60 days with no sale. Report the count and the 5 holding the most units.

If an answer has no `scope.view`, the connector predates the team views: fall back to `status: ["out_of_stock", "deficit_4w", "fba_low_awd"]` with `include_inbound: true`, and say in data notes that the replenishment and ads lists were approximated.

Check `snapshots`: an account whose FBA snapshot is `stale` makes its stock findings provisional; say so.

## Step 4. Buy Box held by someone else

`get_buy_box_status` with `holder: "other_seller"`, `hours: 48`, `limit: 50`. Group the rows by `winner_seller_id`:
- **A cluster**: one outside seller holding 3 or more of our listings, or any listing of a Step 2 best seller, is a finding (a reseller or a hijacker), with its listings, its price against ours and whether it ships FBM.
- A single listing with low `units_30d` is a watch item, not critical.
- `rotation_likely: true` means two of our own accounts may be rotating; read `unit_share_pct` before calling it lost.

## Step 5. Suppressed listings

`get_listing_issues` with `priority: "high"` and `marketplaces` = the selling marketplaces (the all-marketplace read is slow). Every high row is a finding: stock on hand, selling, and hidden from search. Then `priority: "medium"` with `sort: "revenue"`, `limit: 10`: report the ones with revenue in the last 30 days.

## Step 6. Account Health

`get_account_health` with no filters. Every account x marketplace whose `verdict` is `red` or `amber`, or whose `account_status` is not `NORMAL`, is a **Critical** finding: the marketplace, the worst metric with its `display` (value against Amazon's own target) and "fix in Seller Central → Performance → Account Health". `is_stale`, a failed pull (`check.last_error`) and green "below target, not enforced" metrics go in data notes; a row with `verdict: null` has no snapshot yet and is never healthy. For the full card, the dlv-account-health skill.

## Step 7. Business Check: only what is new

`get_business_check` with `status: "finding"`, `limit: 30`, `accounts_per_check: 3`. Report:
- findings with `first_seen` in the last 2 days (`summary.new_findings` counts them);
- a jump in `summary.could_not_run`, or accounts with many `error` checks: the numbers behind those checks cannot be trusted today (data notes);
- `money_leaking.total_per_month` once, as context, not as a finding.

## Step 8. Severity

| Level | Means | Examples |
|---|---|---|
| **Critical** | Losing sales or money every day it waits | best seller out of stock or under 7 days where it sells; Buy Box lost on a best seller; outside-seller cluster; suppressed listing with stock and sales; ads spending on an empty shelf; a region with nothing inbound and many products at risk |
| **High** | Fix this week | replenishment misses (stock exists, wrong place); title or bullets changed outside DLV on a best seller; search share dropped; a new Business Check finding with real money |
| **Watch** | Worth a look, no action yet | single-listing Buy Box losses with low sales; slow stock; chronic counts that grew |

When the same product shows up in several steps (out of stock, Buy Box lost, ads still on), it is ONE finding with all its symptoms, at the highest level.

## Step 9. Answer

```
**Sweep <organization> · <YYYY-MM-DD HH:MM UTC>** · <N> critical, <N> high

**Critical**
1. [<marketplace>] <what>: <numbers>. <since when>. → <action>. Owner: <name or "not set">. (<tool>)
2. ...

**High**
1. ...

**Watch** <one line each, or a count>

**Quiet** <what was checked and was fine, one line: e.g. "US and DE best sellers in stock with the Buy Box; no new Business Check findings">

_Data notes: <stale snapshots, partial cells, checks that could not run, tools skipped, what this sweep cannot see yet>_
```

Link each finding to the page that shows it: `https://app.dlvinsight.com/dashboard/product-pulse`, `/dashboard/replenishment?tab=coverage&view=replenishment` (or `view=ads`, `view=slow`), `/dashboard/search-suppressed`, `/dashboard/inventory-oos`. Product links: the row's `url`, or `https://www.amazon.<marketplace domain>/dp/<child ASIN>`.

**New or still open.** If the previous sweep is available (earlier in the conversation, or a file the schedule keeps), mark each finding NEW, STILL OPEN (with how many sweeps) or RESOLVED, and lead with the new ones.

## Not covered yet

Sales Bands, the category ranks and the Listing Watch alert feed have no MCP tool yet. Say so in data notes when the user asks about them; do not approximate them from other tools.
