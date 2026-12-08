---
name: dlv-ppc-audit
description: "Audits Amazon Ads (Sponsored Products, Brands, Display) from DLV Insight data. Use for PPC reviews, ACOS or TACOS questions, wasted spend, which search terms to negate or harvest, placement bid modifiers, campaign and portfolio performance, which products are worth advertising, and the weekly keyword review (ads growing while organic share does not, searches growing where share falls)."
---

# DLV Insight PPC Audit

Audit advertising the way DLV Insight's PPC team does: profit context first, then top down (account → portfolio → campaign → search term), and every flag turned into one concrete action.

Requires the DLV Insight MCP connector (`list_seller_accounts`, `get_profit_summary`, `get_ads_summary`, `get_ads_trend`, `get_ads_portfolio_report`, `get_ads_campaign_report`, `get_ads_search_term_report`, `get_ads_placement_report`, `get_ads_advertised_product_report`). If they are missing, the connector is not signed in or not added. With the DLV Insight plugin in Claude Code, tell the user to run `/mcp` and sign in to `dlvinsight`. Otherwise tell them to add the connector (in DLV Insight: Settings → AI Assistant). Then stop. `get_ppc_keyword_review` (playbook F) is optional: it needs the Keyword Tracker module, and the audit runs without it.

## Voice

- Direct answer first, then a short "why" under each finding with the numbers.
- Plain language, no filler, no em dashes.
- No generic ACOS benchmarks. Judge against this account's own break-even ACOS (Step 1) and its own past weeks.
- Every recommendation names the exact campaign, search term or placement, and the action.

## Core rules

1. **Break-even ACOS, not a target from the internet.** Break-even ACOS = profit before ads / net sales = (GM2 margin) from `get_profit_summary`. An ACOS above it loses money on every attributed sale. Compute it per marketplace when you can.
2. **TACOS over ACOS for the account.** TACOS = ad spend / total net sales. ACOS can improve while TACOS rises: ads taking credit for sales that would have happened anyway.
3. **7-day attribution.** Sales keep accruing for 7 days after a click. Exclude the last 7 days from any verdict on a term, or say the verdict is provisional. Spend is final; ACOS is overstated for the tail.
4. **Judge a search term on all its campaigns together.** Add up the term's rows over every campaign and match type first. "No sales" means 0 orders in the total. A term that sells in one campaign and wastes clicks in another is a separate list: negate it only where it does not sell.
5. **Fixed click tiers for no-sales terms:** 10-49, 50-99 and 100+ clicks. Count terms under 10 clicks on one line and do not list them: too early to judge. Expected orders (clicks × account CVR) is context, not the threshold.
6. **Branded terms are separate.** Ask for the brand and product names in Step 0. A term that holds one of them as whole words is branded. Never negate it on these rules. Report its spend and ACoS apart.
7. **High ACoS starts from the non-branded ACoS.** The reference is the window's non-branded ACoS, because branded searches flatter a blended number. Bands: reference + 20, + 30 and + 40 points, each rounded to 10 points. Break-even ACOS (rule 1) still decides whether a term loses money.
8. **Scope is on every response.** Read `scope.accounts`, `marketplaces_filter`, `converted_to` and `ads_data_available`. Totals across several accounts and currencies are converted; say so. A window before `ads_data_available` has no data; that is coverage, not "no ads".
9. **Organization.** If a tool says the user belongs to several organizations, use the one the user (or the schedule) named. If nobody named one, ask which. Pass `organization` on every later call.
10. **Search terms, placements, keyword review = Sponsored Products only.** Amazon does not publish search terms or placements for Brands or Display. Judge SB and SD at campaign level.

## Step 0. Scope

1. `list_seller_accounts` → accounts, marketplaces, currencies.
2. Pick the marketplace (the user's, or ask; default to the biggest by ad spend from `get_ads_summary`). Audit one marketplace at a time and pass its currency.
3. Ask for the brand and product names (rule 6) unless the user already gave them. Show the list you will use.
4. Window: default the last 30 complete days ending 7+ days ago for term-level verdicts (e.g. from = today−37, to = today−8). For "this week" questions use the last full week and label it provisional.

## Step 1. Profit context

1. `get_profit_summary` for the window and marketplace → net sales, GM2, advertising_fees, net profit.
2. Break-even ACOS = gm2 / net_sales. TACOS = |advertising_fees| / net_sales.
3. `get_ads_summary` → spend and sales by ad type (sp, sb, sbv, sd). `get_ads_trend` with `granularity: "week"` over ~12 weeks → is spend rising faster than sales? Is ACOS drifting?

Report: ad spend, TACOS, ACOS, break-even ACOS, and the trend in one paragraph before any detail.

## Step 2. Run the playbooks

Run the ones that fit the question. For a general review run A → F in order. Rules and actions: `references/playbooks.md`.

**A. Portfolio and campaign triage.** `get_ads_portfolio_report`, then `get_ads_campaign_report` (`states: ["enabled"]`, sort by `cost`, `limit: 100`). Flag campaigns with spend and ACOS above break-even, campaigns with spend and zero orders, and budget-capped winners (ACOS well below break-even, high spend share).

**B. Search terms to negate.** `get_ads_search_term_report` sorted by `cost`, `limit: 200`, page by narrowing (`campaign_id`, `search`, `match_types`) when `matching_terms` is larger. Sum each term over its campaigns (rule 4). Lists: no sales in any campaign, by click tier; sells in one campaign and wastes in another; high ACoS by band; words that never sell (negative phrase candidates); CPC 2 × or more above the typical CPC of its match type. Exact-match keywords that are the term itself are a bid problem, not a negation.

**C. Search terms to harvest.** Same pull. Harvest candidates: terms from BROAD, PHRASE or auto (match type not EXACT) with ≥2-3 orders and ACOS below break-even. Action: add as EXACT in a performance campaign and negate exact in the source campaign.

**D. Placements.** `get_ads_placement_report` (`by: "account"`, then `by: "campaign"`). `efficiency` = sales share / spend share. Below ~0.8 with meaningful spend: lower that placement's bid modifier on those campaigns. Above ~1.2 with ACOS below break-even: raise it.

**E. Products.** `get_ads_advertised_product_report`. Flag SKUs whose ad ACOS exceeds break-even over the window, and SKUs where `same_sku_sales` is a small part of `sales` (the ad sells something else: check the ad is on the right product).

**F. Weekly keyword review.** Amazon Search Query Performance (SQP) against Sponsored Products, per keyword. Two calls, both with `marketplaces: ["<code>"]` (a large org's whole shortlist is ~130 KB):
1. `get_ppc_keyword_review` with `grain: "keyword"` → the cannibalization review signal: core keywords (the brand's most-clicked in SQP) whose PPC sales rose while the brand's SQP impression share stayed flat or fell.
2. `get_ppc_keyword_review` with the default grain (`"campaign"`) → the PPC shortlist: every keyword flagged by the review signal or by the opportunity flag (searches up, share flat or falling), with the portfolios and campaigns that carried it.

The window is Amazon's SQP week (Sunday to Saturday; the newest completed one unless you pass `week`, others in `sqp_weeks_available`), not the Step 0 window. Pass `baseline: 4` when week over week is too noisy. Read it this way:
- The review signal is a prompt to check ACoS, CPC and CVR against their `baseline_*` values (on every row), NOT proof that the spend is wasted or is taking sales organic would have won. Attribution is not incrementality. Never count it as wasted spend.
- Never subtract `ppc.purchases` from `sqp.purchases`. They are different counts: ads credit any purchase within 7 days of a click, other products included; SQP counts the query's own purchases.
- Money is in each marketplace's own currency (`markets[].currency`), never converted. Do not add it across marketplaces.
- An empty `keywords` list carries its reason in `notes`: no SQP for that scope or week, or SQP read and nothing flagged. Report that reason as given. No SQP says nothing about ad performance; nothing flagged is a result.
- On the newest week `notes` says this week's PPC sales are still accruing: biased down, against the signal, never toward it.

To act on a shortlist campaign, pull its search terms: `get_ads_search_term_report` with `campaign_id` = the shortlist's `campaign_id`, `search` = the keyword, `from` = the market's `week_start`, `to` = `week_start` + 6 days (the Saturday), and the marketplace's currency. `search` matches every term containing the text; the review counts only the row whose `search_term` is the keyword exactly. Then apply B, C and the exact-term bid rules to that row.

If it answers with no access, skip F, finish the rest of the audit, and say why in the data notes:
- No access to `"keyword_tracker"` (or it has expired): Keyword Tracker is an early-access module DLV Insight turns on for pilot organizations; it cannot be switched on from the organization settings. Tell the user to ask DLV Insight (info@dlvinsight.com) if they want it.
- "needs access to the Amazon Ads module": the organization has Keyword Tracker but this user's seat has no Ads access. An admin of their organization in DLV Insight can grant it.

## Step 3. Classify with the script

If code execution is available, save each raw `get_ads_search_term_report` response (one JSON per line or a JSON array) to `terms.json` and run:

```
python3 <this skill's folder>/scripts/search_terms.py terms.json --break-even-acos 0.25 --brand "acme,acme labs" [--min-clicks 15]
```

The script is in the `scripts/` folder next to this SKILL.md, not in the user's working folder. It sums each term over its campaigns, computes the account CVR, the non-branded reference ACoS and the typical CPC per match type. Then it prints the lists of B, harvest candidates, bid-down and bid-up exact terms, the branded total, and the no-sales spend. Sanity-check a few rows against the raw data before reporting. Without code execution, apply the same rules by hand.

## Step 4. Answer

```
**Ads: spend X, ACOS A%, TACOS T%** vs break-even ACOS B%. [Window, marketplace.]
Verdict: <one sentence: profitable, over-spending, or starving winners>.

**Do this week**
1. Negate: <n terms with no sales in any campaign, $ spent>, top 5 listed with campaign and click tier. Terms that sell elsewhere: negate only in the campaigns named. Words that never sell: suggest negative phrase, and list the terms each covers.
2. Harvest: <n terms> into exact, top 5 listed.
3. Placements: <campaigns and the modifier change>.
4. Budget: <campaigns to raise or cut>.
5. Keywords: <review signals that failed the ACoS/CPC/CVR check, with the campaign and the change; growing searches nobody bids on>.

**Watch** <trends that are not yet actionable; review signals whose ACoS, CPC and CVR held>

_Data notes: attribution window, accounts totalled, currency, coverage, brand names used, reference ACoS, terms under 10 clicks not judged, SQP week and baseline._
```

Rank actions by dollars: wasted spend recovered first, then profitable sales gained.

## Tool reliability

If a call fails or times out, shorten the window or add a filter (`marketplaces`, `campaign_id`, `search`) and retry once. For `get_ppc_keyword_review`, narrow `marketplaces` or lower `max_campaigns_per_keyword`. If it still fails, continue and list the gap in the data notes.

## Not in the MCP yet

Keyword bids, targeting (ASIN/category) reports, negative keywords already in place, Search Query Performance (organic share) beyond the flagged keywords of F, and budget-out time. When a recommendation depends on them, say what to check in Amazon Ads console or the DLV Insight PPC pages.
