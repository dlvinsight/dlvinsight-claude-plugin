#!/usr/bin/env python3
"""Classify DLV Insight search terms into negate / harvest / bid actions.

Input: raw get_ads_search_term_report results, as a JSON array or one JSON
object per line (several pages are fine; rows are de-duplicated).

Usage:
  python3 search_terms.py terms.json --break-even-acos 0.25 [--min-clicks 15] [--top 25]

--break-even-acos  GM2 / net sales from get_profit_summary (same marketplace, same window).
Rules are documented in references/playbooks.md.
"""
import argparse
import json
import sys


def load(path):
    text = (sys.stdin if path == "-" else open(path)).read().strip()
    try:
        data = json.loads(text)
        docs = data if isinstance(data, list) else [data]
    except json.JSONDecodeError:
        docs = [json.loads(line) for line in text.splitlines() if line.strip()]
    rows, seen = [], set()
    for d in docs:
        for r in d.get("search_terms", []):
            key = (r.get("search_term"), r.get("campaign_id"), r.get("ad_group"), r.get("keyword"), r.get("match_type"))
            if key not in seen:
                seen.add(key)
                rows.append(r)
    return rows, docs


def f(x):
    return float(x) if x is not None else 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--break-even-acos", type=float, required=True)
    ap.add_argument("--min-clicks", type=int, default=15)
    ap.add_argument("--top", type=int, default=25)
    a = ap.parse_args()
    be, mc = a.break_even_acos, a.min_clicks

    rows, docs = load(a.file)
    if not rows:
        sys.exit("No search_terms rows found. Paste the raw tool results.")

    totals = next((d.get("totals") for d in docs if d.get("totals")), None)
    if totals and f(totals.get("clicks")):
        cvr = f(totals.get("orders")) / f(totals.get("clicks"))
        src = "account totals"
    else:
        cvr = sum(f(r.get("orders")) for r in rows) / max(1.0, sum(f(r.get("clicks")) for r in rows))
        src = "returned rows (biased toward high spenders)"
    spend_all = sum(f(r.get("spend")) for r in rows)
    exact_terms = {r["search_term"].lower() for r in rows if (r.get("match_type") or "").upper() == "EXACT"}

    negate, harvest, bid_down, bid_up = [], [], [], []
    for r in rows:
        clicks, orders, spend, sales = f(r.get("clicks")), f(r.get("orders")), f(r.get("spend")), f(r.get("sales"))
        acos = spend / sales if sales else None
        mt = (r.get("match_type") or "").upper()
        term = (r.get("search_term") or "").lower()
        is_own_exact = mt == "EXACT" and term == (r.get("keyword") or "").lower()
        expected = clicks * cvr

        if is_own_exact:
            if acos is not None and orders >= 3 and acos > 1.3 * be:
                bid_down.append((r, acos, min(0.3, 1 - be / acos)))
            elif acos is not None and orders >= 5 and acos < 0.6 * be:
                bid_up.append((r, acos))
            continue

        if (clicks >= mc and orders == 0 and expected >= 2) or (acos is not None and acos > 1.5 * be and clicks >= 2 * mc):
            negate.append((r, acos, expected))
        elif mt != "EXACT" and orders >= 2 and acos is not None and acos <= be and term not in exact_terms:
            harvest.append((r, acos))

    ccy = next((d.get("period", {}).get("currency") for d in docs if d.get("period")), "")
    wasted = sum(f(r.get("spend")) for r, _, _ in negate)

    print(f"{len(rows)} terms, spend {spend_all:,.0f} {ccy}. Break-even ACOS {be:.1%}. CVR {cvr:.2%} from {src}.")
    if docs[0].get("matching_terms") and docs[0]["matching_terms"] > len(rows):
        print(f"NOTE: {docs[0]['matching_terms']:,} terms match but only {len(rows)} were pulled; the tail is unaudited.")
    print(f"\nWasted spend (negate candidates): {wasted:,.0f} {ccy} = {wasted / spend_all:.1%} of the spend pulled\n")

    def show(title, items, fmt):
        print(f"== {title} ({len(items)})")
        for it in items[: a.top]:
            print("  " + fmt(it))
        print()

    negate.sort(key=lambda x: -f(x[0].get("spend")))
    show("NEGATE (exact, in the campaign shown)", negate, lambda x: (
        f"{x[0]['search_term'][:50]:50} spend {f(x[0].get('spend')):>9,.0f} clicks {f(x[0].get('clicks')):>5,.0f} "
        f"orders {f(x[0].get('orders')):>3,.0f} exp {x[2]:.1f} acos {'-' if x[1] is None else f'{x[1]:.0%}'} "
        f"| {x[0].get('match_type')} {x[0].get('keyword') or ''} | {x[0].get('campaign')}"))

    harvest.sort(key=lambda x: -f(x[0].get("orders")))
    show("HARVEST (add as EXACT, negate exact in source)", harvest, lambda x: (
        f"{x[0]['search_term'][:50]:50} orders {f(x[0].get('orders')):>4,.0f} acos {x[1]:.0%} cpc {f(x[0].get('cpc')):.2f} "
        f"| from {x[0].get('match_type')} | {x[0].get('campaign')}"))

    bid_down.sort(key=lambda x: -f(x[0].get("spend")))
    show("BID DOWN (exact keyword)", bid_down, lambda x: (
        f"{x[0]['search_term'][:50]:50} acos {x[1]:.0%} -> cut bid {x[2]:.0%} spend {f(x[0].get('spend')):,.0f} | {x[0].get('campaign')}"))

    bid_up.sort(key=lambda x: -f(x[0].get("orders")))
    show("BID UP (exact keyword, well under break-even)", bid_up, lambda x: (
        f"{x[0]['search_term'][:50]:50} acos {x[1]:.0%} orders {f(x[0].get('orders')):,.0f} | {x[0].get('campaign')}"))


if __name__ == "__main__":
    main()
