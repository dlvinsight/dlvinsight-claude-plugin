---
name: dlv-account-health
description: "Runs a daily Amazon Account Health check from DLV Insight: account status, Account Health Rating (AHR), order defect rate, late shipment rate, cancellation, valid tracking and on-time delivery, every policy violation category and active warnings, each against Amazon's own target, rolled up to one red / amber / green verdict per account and marketplace with the issues to fix first. Use when the user asks whether an account is healthy or at risk of suspension, asks about one health metric (AHR, order defect rate, late shipment rate, a policy violation), or wants a daily account check."
---

# DLV Insight Account Health Check

A daily smoke alarm for the Amazon account. DLV Insight pulls Amazon's Account Health once a day per account and marketplace, scores every metric against Amazon's own target, and gives one verdict per account and marketplace. This skill reads that and comes back with the verdict and what to fix first.

Requires the DLV Insight MCP connector (`list_seller_accounts`, `get_account_health`). If they are missing, the connector is not signed in or not added. With the DLV Insight plugin in Claude Code, tell the user to run `/mcp` and sign in to `dlvinsight`. Otherwise tell them to add the connector (in DLV Insight: Settings → AI Assistant). Then stop. If `get_account_health` answers "no access", the Account Health module is not enabled for this organization: say so and stop.

## Voice

- Verdict first. No preamble.
- One line per issue: where, what, value against target, the action.
- Plain language, no filler, no em dashes. Numbers as the tool prints them (`display`).
- A green day is a short answer, and that is a good result.

## How DLV decides the colours (do not re-score)

The verdict is computed by DLV from Amazon's own status and Amazon's own target for that account and marketplace, never from a threshold of ours. Read `verdict`, `color` and `note`; do not recompute them.

- **Status mapping.** Metric GOOD = green, FAIR = amber, BAD / POOR = red. AHR GREAT / GOOD = green, AT_RISK = amber, CRITICAL = red. Account status NORMAL = green, AT_RISK = amber, any other (DEACTIVATED, SUSPENDED…) = red. An unknown status = amber. FAIR is real (seen on cancellation rate at 10% vs a 3% target).
- **Worst metric wins.** One red metric makes the account x marketplace red. `overall.verdict` is the worst account x marketplace. A single red gate outranks five green ones.
- **Targets differ** by account and marketplace (cancellation is 2.5% on one account, 3% on another). Print the row's own target; never substitute a standard number.
- **Rates are fractions.** `value` and `target` of a `unit: "rate"` metric are 0-1 (`0.01` = 1%); `value_pct` / `target_pct` and `display` are already in %. Never render `0.01` as "0.01%".
- **AHR scale differs by marketplace**: 0-1000 in the US, 0-200 in the other marketplaces. Do not compare an AHR across marketplaces, and do not judge it against a fixed number: read its status.
- **n/a is not a failure.** `color: "na"` means no orders, shipments or units in the metric's window (an FBA-only seller's seller-fulfilled metrics: valid tracking, on-time delivery, FBM order defect rate; an idle marketplace) or a metric Amazon does not report in that marketplace (unit on-time delivery is US-only). Show it as n/a, never as a red zero.
- **Below target, not enforced.** A metric whose Amazon status is GOOD but whose value fails its own target stays green (that is what Amazon enforces) and carries `note: "below target, not enforced"` (seen: on-time delivery 70-79% against > 97%). Keep it green, but list it under Fix first after any red and amber: the seller still wants to know.
- **Stale.** `is_stale: true` = the snapshot is more than 3 days old. Show it next to the verdict as STALE; it does not change the colour, but the account is not vouched for today.
- **History.** Amazon keeps no history. With `history_days`, the series starts on the first day DLV stored a snapshot; days without a pull are absent, not zero.

## The five gates

Check them in order of how fast they can hurt:

1. **Master**: account status and Account Health Rating.
2. **Customer experience**: Order Defect Rate FBA and FBM, Late Shipment Rate, Pre-fulfilment Cancellation Rate, Invoice Defect Rate.
3. **Delivery quality**: Valid Tracking Rate, On-Time Delivery Rate, Unit On-Time Delivery Rate (14 days, US).
4. **Policy compliance**: every 6-month policy and complaint category the tool returns (listing policy, suspected and received IP, authenticity, condition, safety, food and product safety, product reviews policy, restricted products, document requests, other). Not a named subset: a category Amazon adds later shows up as a row.
5. **Open warnings**: active policy warnings (any above 0 is amber).

## Step 1. Scope

`list_seller_accounts` → accounts and marketplaces. If the user named an account or a marketplace, use it; otherwise check all of them. If a tool says the user belongs to several organizations, use the one the user (or the schedule) named. If nobody named one, ask which. Pass `organization` on every later call.

## Step 2. Read

`get_account_health` with `accounts` / `marketplaces` when the user named them, otherwise no filters. Add `history_days: 30` only when the user asks for a trend ("is it getting worse", "since when").

The answer holds `overall` (the worst verdict and counts), `fix_first` (red, then amber, then below-target metrics across every account x marketplace), and `accounts[]`, one per account x marketplace, each with `snapshot_date`, `age_days`, `is_stale`, `verdict`, `account_status`, `ahr`, `worst_metric` and every `metrics[]` row (`gate`, `label`, `display`, `color`, `note`).

- `verdict: null` on a row = no snapshot yet: its `note` says whether the first pull is still running or failed. Never read it as healthy.
- An empty `accounts` with `message` = nothing to read yet: pass the message on and stop. Never call it healthy.
- `check.last_error` = the latest pull failed; the stored snapshot (if any) still stands. Say so in the data notes.

## Step 3. Answer

One card per account x marketplace that is not green, worst first, then one line for all the green ones.

```
Account Health · <account> · <marketplace> · snapshot <date> (<age> days old<, STALE if is_stale>)
Overall: <RED | AMBER | GREEN>   AHR <score> <status>   Account <status>

Gate       Metric                      Value      Target     Status
Master     Account status              <status>              <G/A/R>
Master     Account Health Rating       <score>               <G/A/R>
Customer   Order Defect Rate (FBA)     <v>%       < <t>%     <G/A/R or n/a>
Customer   Order Defect Rate (FBM)     <v>%       < <t>%     <G/A/R or n/a>
Customer   Late Shipment Rate          <v>%       < <t>%     <G/A/R or n/a>
Customer   Cancellation Rate           <v>%       < <t>%     <G/A/R or n/a>
Delivery   Valid Tracking Rate         <v>%       > <t>%     <G/A/R or n/a>
Delivery   On-Time Delivery Rate       <v>%       > <t>%     <G/A/R or n/a><, below target, not enforced>
Delivery   Unit On-Time Delivery 14d   <v>%       > <t>%     <G/A/R or n/a>
Policy     <category> (6m)             <n>        = <t>      <G/A/R>   (one row per category not green; the green ones as one line)
Policy     Active warnings             <n>        = 0        <G/A/R>

Fix first:
1. <worst red metric, plain-English action>
2. <next>
<n>. <green but below target: "X is <v>% against Amazon's <t>: not enforced here, but ...">
```

Then: `Green: <account> <marketplaces>, all snapshots current.` and `_Data notes: <stale snapshots, failed pulls, marketplaces with no snapshot yet>_`.

If every account x marketplace is green, current and has no below-target metric: one line, `All green: <n> account x marketplace(s), snapshots <date>. Nothing urgent today.`

Link to the page: `https://app.dlvinsight.com/dashboard/account-health`. Amazon's own page for acting on it: Seller Central → Performance → Account Health.

## Worked example

US: AHR 245 GOOD (green). Order Defect Rate 0.4% vs < 1% (green). Late Shipment Rate 6.1% vs < 4% (red). Valid Tracking 97% (green). 1 listing policy violation, status BAD (red).

Overall: RED. Fix first: (1) Late Shipment Rate is 6.1%, above Amazon's 4% ceiling: check carriers and handling time on recent seller-fulfilled orders. (2) Resolve the open listing policy violation in Account Health before it compounds.

## Quality self-check

- Did I use the latest snapshot per account x marketplace, print its date and age, and mark it STALE over 3 days?
- Did I use the tool's `verdict` and `color`, not my own thresholds, and each metric's own target?
- Did I show rates in % (from `display` or `value_pct`), never a fraction with a % sign?
- Did I show n/a metrics as n/a, not as a red zero?
- Did I list every policy category not green, not just listing violations?
- Did I list green "below target, not enforced" metrics under Fix first, after red and amber?
- Did I avoid comparing AHR scores across marketplaces?
- Did I treat a missing snapshot as "not checked yet", never as healthy?
- Did I lead with the worst account x marketplace and give a concrete next step, not a data dump?

## Common mistakes

- Treating a green AHR as "all fine" while a policy category is red.
- Reporting a rate without its target (2% ODR means nothing without < 1%).
- Hard-coding a target. Amazon's targets vary; the tool's `target` is canon.
- Rendering an FBA-only seller's valid tracking or on-time delivery as a failure: it is n/a.
- Saying "nothing to say" about a GOOD status whose value is far below target: keep it green, but list it.
- Checking only the main marketplace: each marketplace has its own account status and metrics.

## Notes

Read-only. This skill never writes to the account and never asks Amazon for a new pull; the page's "Check now" does that.
