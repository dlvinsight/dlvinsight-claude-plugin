#!/usr/bin/env python3
"""Classify DLV Insight search terms into negate / harvest / bid actions.

Input: raw get_ads_search_term_report results, as a JSON array or one JSON
object per line (several pages are fine; rows are de-duplicated).

Usage:
  python3 search_terms.py terms.json --break-even-acos 0.25 \
      [--brand "acme,acme labs"] [--min-clicks 15] [--top 25]

--break-even-acos  GM2 / net sales from get_profit_summary (same marketplace, same window).
--brand            Brand and product names, comma separated. A term that holds one
                   of them as whole words is branded: it is listed apart and never
                   a negate candidate.
Rules are documented in references/playbooks.md.

The script judges each search term on the sum of all its campaign rows first.
A term with no order in any campaign is "no sales"; a term that sells in one
campaign and wastes in another is listed apart. Only rows that were pulled are
summed: if `matching_terms` is larger than the pull, the tail is not audited.
"""
import argparse
import json
import re
import statistics
import sys
from collections import defaultdict

CLICK_TIERS = [(100, "100+"), (50, "50-99"), (10, "10-49")]
STOP_WORDS = {
    "a", "an", "and", "the", "for", "with", "of", "in", "on", "to", "by", "or", "at",
    "from", "pack", "set", "pcs", "piece", "pieces", "inch", "oz", "lb", "ml", "x",
}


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


def words(text):
    return re.findall(r"[a-z0-9']+", (text or "").lower())


def brand_matcher(names):
    pats = [re.compile(r"(?<![a-z0-9])" + re.escape(n.strip().lower()) + r"(?![a-z0-9])")
            for n in names if n.strip()]
    return lambda term: any(p.search((term or "").lower()) for p in pats)


def band_edges(ref):
    """ACoS bands that start 20, 30 and 40 points above the reference, rounded to 10 points."""
    r = lambda x: int(x * 10 + 0.5 + 1e-9) / 10
    return r(ref + 0.20), r(ref + 0.30), r(ref + 0.40)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--break-even-acos", type=float, required=True)
    ap.add_argument("--brand", default="")
    ap.add_argument("--min-clicks", type=int, default=15)
    ap.add_argument("--top", type=int, default=25)
    a = ap.parse_args()
    be, mc = a.break_even_acos, a.min_clicks
    is_branded = brand_matcher(a.brand.split(","))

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
    ccy = next((d.get("period", {}).get("currency") for d in docs if d.get("period")), "")
    spend_all = sum(f(r.get("spend")) for r in rows)

    # 1. Sum each search term over all its campaign rows.
    terms = defaultdict(lambda: {"clicks": 0.0, "orders": 0.0, "spend": 0.0, "sales": 0.0, "rows": []})
    for r in rows:
        t = terms[(r.get("search_term") or "").lower()]
        for k in ("clicks", "orders", "spend", "sales"):
            t[k] += f(r.get(k))
        t["rows"].append(r)

    # 2. Reference ACoS = non-branded ACoS of the pull (branded searches flatter a blended number).
    nb = [t for term, t in terms.items() if not is_branded(term)]
    nb_spend, nb_sales = sum(t["spend"] for t in nb), sum(t["sales"] for t in nb)
    ref = nb_spend / nb_sales if nb_sales else None
    bands = band_edges(ref) if ref is not None else None

    # 3. Typical CPC per (match type) over non-branded terms with 10+ clicks.
    cpcs = defaultdict(list)
    for r in rows:
        if f(r.get("clicks")) >= 10 and not is_branded(r.get("search_term")):
            cpcs[(r.get("match_type") or "").upper()].append(f(r.get("spend")) / f(r.get("clicks")))
    typical_cpc = {mt: statistics.median(v) for mt, v in cpcs.items() if len(v) >= 5}

    exact_terms = {(r.get("search_term") or "").lower() for r in rows if (r.get("match_type") or "").upper() == "EXACT"}
    no_sales, mixed, high_acos, harvest, bid_down, bid_up, branded, cpc_outliers = [], [], [], [], [], [], [], []
    under_tier = 0

    for term, t in terms.items():
        if is_branded(term):
            branded.append((term, t))
            continue
        acos = t["spend"] / t["sales"] if t["sales"] else None
        if t["orders"] == 0:
            tier = next((label for lo, label in CLICK_TIERS if t["clicks"] >= lo), None)
            if tier:
                no_sales.append((term, t, tier, t["clicks"] * cvr))
            elif t["clicks"] > 0:
                under_tier += 1
        else:
            wasting = [r for r in t["rows"] if f(r.get("orders")) == 0 and f(r.get("clicks")) >= mc]
            if wasting and len(t["rows"]) > 1:
                mixed.append((term, t, wasting))
            if bands and acos is not None and acos >= bands[0] and t["clicks"] >= mc:
                label = f"{bands[2]:.0%}+" if acos >= bands[2] else (
                    f"{bands[1]:.0%}-{bands[2]:.0%}" if acos >= bands[1] else f"{bands[0]:.0%}-{bands[1]:.0%}")
                high_acos.append((term, t, acos, label))

        for r in t["rows"]:
            mt = (r.get("match_type") or "").upper()
            clicks, orders = f(r.get("clicks")), f(r.get("orders"))
            racos = f(r.get("spend")) / f(r.get("sales")) if f(r.get("sales")) else None
            if clicks >= 10 and mt in typical_cpc and f(r.get("spend")) / clicks >= 2 * typical_cpc[mt]:
                cpc_outliers.append((r, f(r.get("spend")) / clicks, typical_cpc[mt]))
            if mt == "EXACT" and term == (r.get("keyword") or "").lower():
                if racos is not None and orders >= 3 and racos > 1.3 * be:
                    bid_down.append((r, racos, min(0.3, 1 - be / racos)))
                elif racos is not None and orders >= 5 and racos < 0.6 * be:
                    bid_up.append((r, racos))
            elif mt != "EXACT" and orders >= 2 and racos is not None and racos <= be and term not in exact_terms:
                harvest.append((r, racos))

    # 4. Words that never sell: in 3+ no-sales terms, 10+ clicks in total, never in a term with an order.
    word_stats = defaultdict(lambda: {"terms": 0, "clicks": 0.0, "spend": 0.0})
    selling_words = set()
    for term, t in terms.items():
        ws = {w for w in words(term) if w not in STOP_WORDS and not w.isdigit() and len(w) > 2}
        if t["orders"] > 0:
            selling_words |= ws
        else:
            for w in ws:
                word_stats[w]["terms"] += 1
                word_stats[w]["clicks"] += t["clicks"]
                word_stats[w]["spend"] += t["spend"]
    for term, _ in branded:
        selling_words |= set(words(term))
    dead_words = sorted(((w, s) for w, s in word_stats.items()
                         if s["terms"] >= 3 and s["clicks"] >= 10 and w not in selling_words),
                        key=lambda x: -x[1]["spend"])

    wasted = sum(t["spend"] for _, t, _, _ in no_sales)
    print(f"{len(terms)} search terms in {len(rows)} campaign rows, spend {spend_all:,.0f} {ccy}. "
          f"Break-even ACOS {be:.1%}. CVR {cvr:.2%} from {src}.")
    if ref is not None:
        print(f"Reference ACoS (non-branded): {ref:.0%}. High-ACoS bands start at {bands[0]:.0%}, {bands[1]:.0%}, {bands[2]:.0%}.")
    if docs[0].get("matching_terms") and docs[0]["matching_terms"] > len(rows):
        print(f"NOTE: {docs[0]['matching_terms']:,} rows match but only {len(rows)} were pulled; the tail is not audited.")
    print(f"\nNo-sales spend (all campaigns summed, 10+ clicks): {wasted:,.0f} {ccy} = "
          f"{wasted / spend_all if spend_all else 0:.1%} of the spend pulled. "
          f"{under_tier} more no-sales terms have under 10 clicks: too early to judge.\n")

    def show(title, items, fmt):
        print(f"== {title} ({len(items)})")
        for it in items[: a.top]:
            print("  " + fmt(it))
        print()

    no_sales.sort(key=lambda x: -x[1]["spend"])
    show("NO SALES IN ANY CAMPAIGN (negate exact where it spends)", no_sales, lambda x: (
        f"[{x[2]:>5}] {x[0][:48]:48} spend {x[1]['spend']:>8,.0f} clicks {x[1]['clicks']:>5,.0f} "
        f"exp orders {x[3]:.1f} | {len(x[1]['rows'])} campaign row(s)"))

    mixed.sort(key=lambda x: -sum(f(r.get('spend')) for r in x[2]))
    show("SELLS IN ONE CAMPAIGN, WASTES IN ANOTHER (negate only where it does not sell)", mixed, lambda x: (
        f"{x[0][:48]:48} orders {x[1]['orders']:>3,.0f} total | wasting in: "
        + "; ".join(f"{r.get('campaign')} ({f(r.get('clicks')):,.0f} clicks)" for r in x[2][:3])))

    high_acos.sort(key=lambda x: -x[1]["spend"])
    show("HIGH ACOS vs the non-branded reference", high_acos, lambda x: (
        f"[{x[3]:>8}] {x[0][:48]:48} acos {x[2]:.0%} spend {x[1]['spend']:>8,.0f} orders {x[1]['orders']:,.0f}"))

    show("WORDS THAT NEVER SELL (negative phrase candidates, check each)", dead_words, lambda x: (
        f"{x[0]:24} in {x[1]['terms']} terms, {x[1]['clicks']:,.0f} clicks, spend {x[1]['spend']:,.0f}"))

    cpc_outliers.sort(key=lambda x: -f(x[0].get("spend")))
    show("CPC 2x OR MORE ABOVE THE TYPICAL CPC of its match type", cpc_outliers, lambda x: (
        f"{(x[0].get('search_term') or '')[:48]:48} cpc {x[1]:.2f} vs typical {x[2]:.2f} "
        f"| {x[0].get('match_type')} | {x[0].get('campaign')}"))

    harvest.sort(key=lambda x: -f(x[0].get("orders")))
    show("HARVEST (add as EXACT, negate exact in source)", harvest, lambda x: (
        f"{x[0]['search_term'][:48]:48} orders {f(x[0].get('orders')):>4,.0f} acos {x[1]:.0%} cpc {f(x[0].get('cpc')):.2f} "
        f"| from {x[0].get('match_type')} | {x[0].get('campaign')}"))

    bid_down.sort(key=lambda x: -f(x[0].get("spend")))
    show("BID DOWN (exact keyword)", bid_down, lambda x: (
        f"{x[0]['search_term'][:48]:48} acos {x[1]:.0%} -> cut bid {x[2]:.0%} spend {f(x[0].get('spend')):,.0f} | {x[0].get('campaign')}"))

    bid_up.sort(key=lambda x: -f(x[0].get("orders")))
    show("BID UP (exact keyword, well under break-even)", bid_up, lambda x: (
        f"{x[0]['search_term'][:48]:48} acos {x[1]:.0%} orders {f(x[0].get('orders')):,.0f} | {x[0].get('campaign')}"))

    b_spend = sum(t["spend"] for _, t in branded)
    b_sales = sum(t["sales"] for _, t in branded)
    print(f"== BRANDED (never negated here) ({len(branded)}): spend {b_spend:,.0f} {ccy}, "
          f"ACoS {b_spend / b_sales:.0%}" if b_sales else f"== BRANDED ({len(branded)}): spend {b_spend:,.0f} {ccy}, no sales")
    if not a.brand:
        print("  No --brand given: branded terms are mixed into the lists above. Ask for the brand names.")


if __name__ == "__main__":
    main()
