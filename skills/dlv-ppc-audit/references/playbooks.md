# PPC playbooks

All thresholds are relative to the account. `BE` = break-even ACOS = GM2 / net sales for the same marketplace and window. `CVR` = account orders / clicks from the search-term `totals` block.

## A. Portfolio and campaign triage

| Flag | Rule | Action |
|---|---|---|
| Bleeding campaign | spend ≥ 2% of account spend, ACOS > 1.3 × BE, ≥ 30 clicks | Lower bids 15-25% or pause the worst ad groups. Check its search terms (B). |
| Spend, no sales | spend ≥ 3 × average CPC × (1 / CVR) and 0 orders | Pause or cut bids hard; check the listing is buyable (stock, Buy Box, suppression). |
| Starved winner | ACOS < 0.7 × BE, ≥ 5 orders | Raise budget or bids 10-20%. Check whether the budget runs out (not in MCP: Ads console). |
| Brand defense cost | campaign or term contains the brand name, ACOS very low | Fine, but it is not incremental. Report it apart from non-branded performance. |
| Paused / archived with spend | state not enabled but spend in window | Spend from before the change; ignore unless the date matters. |

Sponsored Brands (`sb`, `sbv`) and Display (`sd`) are judged here only; they have no search-term or placement data.

## B. Negate

A term is a negate candidate when either:
- clicks ≥ `min_clicks` (default 15) AND orders = 0 AND expected orders (clicks × CVR) ≥ 2, or
- ACOS > 1.5 × BE AND clicks ≥ 2 × `min_clicks`.

Do NOT negate:
- the exact keyword itself in its own EXACT campaign (that is a bid problem: lower the bid),
- branded terms (your brand, product names),
- terms whose clicks sit mostly in the last 7 days (attribution still open).

Action: negative EXACT in the campaign that spent on it. If the same irrelevant word appears in many terms (a wrong size, gender, material, competitor brand), suggest one negative PHRASE for the word, and list the terms it covers.

## C. Harvest

A term is a harvest candidate when:
- match type is BROAD, PHRASE or auto (targeting shown instead of a keyword), and
- orders ≥ 2 (≥ 3 for high-CPC terms), and
- ACOS ≤ BE.

Skip terms already running as an EXACT keyword elsewhere (the same `search_term` with `match_type` EXACT in the pull). Action: add as EXACT to a performance campaign at about the term's current CPC, and add it as negative EXACT in the source campaign so the two do not compete.

## Exact-term bids

For EXACT rows where the term equals the keyword:
- ACOS > 1.3 × BE with ≥ 3 orders: bid down by (1 − BE / ACOS), capped at 30%.
- ACOS < 0.6 × BE with ≥ 5 orders: bid up 10-20%.

## D. Placements

`efficiency` = sales share / spend share.
- < 0.8 on a campaign with meaningful spend: cut that placement's modifier (Top of Search or Product Pages) by 10-30%, or bid down the base and keep the modifier on the efficient placement.
- > 1.2 and ACOS < BE: raise that placement's modifier.
- "Off Amazon" is Sponsored Display / audience traffic; low efficiency there usually means cut it.

## E. Products

- ACOS > BE for the SKU over the whole window: lower bids on its ads or narrow to its best terms. If the product's own margin is thin, advertising may never pay; say so.
- `same_sku_sales` / `sales` low (< 50%): most attributed sales are halo. Fine if they are your products; check the ad is on the product shoppers want.
- High spend, falling sales across all its terms at once: check stock, suppression, price and Buy Box before touching bids.

## F. Weekly keyword review

`get_ppc_keyword_review`, one marketplace per call. Every figure is one SQP week (Sunday to Saturday) against its `baseline` (the week before, or the average of the 4 before). The tool's `reading_guide` states the exact thresholds.

**Review signal** (core keyword, PPC sales up, impression share flat or falling). Check the row's `ppc` against its own `baseline_*`:

| What the row shows | Read | Action |
|---|---|---|
| ACoS ≤ BE, ACoS, CPC and CVR near baseline | Ads grew without getting less efficient. | Keep. Put it under Watch. Only a pause test on that term shows what organic would have kept; suggest one only if the user asks whether the spend is incremental. |
| ACoS > BE, or ACoS > 1.3 × `baseline_acos_pct` | Paying more per sale while share did not move. | Bid down the campaigns carrying it (shortlist `campaigns`, top spend first), using the exact-term bid rule. |
| CPC up, CVR steady | A dearer auction, same shoppers. | Check that campaign's placements (D); bid down only if ACoS > BE. |
| CVR down | Shoppers click and do not buy. | Check listing, price, stock and Buy Box (E) before touching bids. |

**Opportunity** (searches up, impression share flat or falling). Demand the brand did not keep pace with.
- `campaigns` empty: no Sponsored Products spend on that search this week. If the keyword is relevant, add it as EXACT in a performance campaign.
- `campaigns` listed, ACoS < BE: raise bids or budget on them 10-20% (as for a starved winner).
- `campaigns` listed, ACoS > BE: buying the share back with bids loses money. Check listing, price and reviews against what ranks on that search instead.

Do not:
- call review-signal spend wasted, or add it to the wasted-spend total;
- subtract `ppc.purchases` from `sqp.purchases`, or read their difference as organic sales;
- add money across marketplaces (each is in its own `markets[].currency`);
- explain an empty result yourself: quote the reason in `notes`.

`unattributed_ppc_spend` in a market is search-term spend that could not be tied to a brand; it is in no keyword's figures. Mention it when it is a large part of spend.

## Wasted spend

Wasted spend = spend on negate candidates in the window. Report it as a monthly figure and as % of total spend. It is the headline number of the audit. Spend behind a keyword review signal is not wasted spend.
