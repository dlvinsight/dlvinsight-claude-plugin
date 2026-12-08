#!/usr/bin/env python3
"""Profit bridge for DLV Insight get_profit_summary results.

Explains a net-profit change between two periods line by line, following the
DLV waterfall (net sales -> GM1 -> GM2 -> GM3 = net profit), and proves the
bridge closes.

Input: a JSON file (or "-" for stdin) holding
    {"current": <get_profit_summary result>, "baseline": <get_profit_summary result>}
Paste the raw tool results as-is.

Usage: python3 profit_bridge.py data.json [--prior-sales 123456.78]
  --prior-sales  average net sales per period over the ~3 periods BEFORE the
                 baseline (same length). Checks whether a refund-rate rise is
                 only the echo of earlier, bigger sales.
"""
import argparse
import json
import sys


def num(x):
    """Keep null as None: the MCP returns null for 'no data', which is not zero."""
    return None if x is None else float(x)


def flatten(r):
    h = r.get("headline") or {}
    m = r.get("margins") or {}
    c = r.get("costs") or {}
    q = r.get("data_quality") or {}
    d = {
        "net_sales": num(h.get("net_sales")),
        "net_profit": num(h.get("net_profit")),
        "units": num(h.get("units_sold")),
        "units_refunded": num(h.get("units_refunded")),
        "orders": num(h.get("orders")),
        "gm1": num(m.get("gm1")),
        "gm2": num(m.get("gm2")),
        "gm3": num(m.get("gm3")),
        "cogs": num(c.get("cost_of_goods")),
        "fees_total": num(c.get("amazon_fees_total")),
        "fba": num(c.get("fba_fees")),
        "referral": num(c.get("referral_fees")),
        "storage": num(c.get("storage_fees")),
        "other_fees": num(c.get("other_fees")),
        "ads": num(c.get("advertising_fees")),
        "promotions": num(c.get("promotions")),
        "refunds": num(c.get("refunds")),
        "cogs_coverage": num(q.get("pct_units_with_cogs")),
        "period": r.get("period") or {},
        "notes": r.get("notes") or [],
    }
    z = lambda k: d[k] or 0.0  # noqa: E731
    # Residuals the MCP does not itemize (see references/metrics.md).
    d["gm1_adjustment"] = z("gm1") - (z("net_sales") - z("cogs"))
    d["fees_unitemized"] = z("fees_total") - (z("fba") + z("referral") + z("storage") + z("other_fees"))
    d["other_income"] = z("gm3") - z("gm2") - z("ads")
    return d


def pct(a, b):
    return None if not b else a / b * 100


def fmt(x, cur=""):
    if x is None:
        return "n/a"
    sign = "-" if x < 0 else ""
    return f"{sign}{cur + ' ' if cur else ''}{abs(x):,.0f}"


def fmt_pct(x):
    return "n/a" if x is None else f"{x:.1f}%"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--prior-sales", type=float, default=None)
    args = ap.parse_args()

    raw = json.load(sys.stdin if args.file == "-" else open(args.file))
    cur, base = flatten(raw["current"]), flatten(raw["baseline"])
    ccy = cur["period"].get("currency", "")
    if ccy != base["period"].get("currency", ""):
        sys.exit("Currencies differ between the two calls; re-run both with the same `currency`.")

    missing = [k for k in ("net_sales", "net_profit", "gm1", "gm2", "gm3") if cur[k] is None or base[k] is None]
    if missing:
        sys.exit(f"No data for {', '.join(missing)} in one period: that is 'no data', not zero. Stop and say so.")

    print(f"Window   {cur['period'].get('from')} .. {cur['period'].get('to')}")
    print(f"Baseline {base['period'].get('from')} .. {base['period'].get('to')}   ({ccy})\n")

    # Headline
    d_profit = cur["net_profit"] - base["net_profit"]
    print(f"{'':24}{'window':>14}{'baseline':>14}{'change':>14}")
    for label, k in (("Net sales", "net_sales"), ("Net profit", "net_profit"), ("Units", "units"), ("Orders", "orders")):
        a, b = cur[k], base[k]
        ch = None if a is None or b is None else a - b
        print(f"{label:24}{fmt(a):>14}{fmt(b):>14}{fmt(ch):>14}  {fmt_pct(pct(ch, b)) if ch is not None else ''}")

    print("\nMargins (of net sales)")
    for label, k in (("GM1 product", "gm1"), ("GM2 channel", "gm2"), ("GM3 = net", "gm3")):
        a, b = pct(cur[k], cur["net_sales"]), pct(base[k], base["net_sales"])
        print(f"  {label:22}{fmt_pct(a):>12}{fmt_pct(b):>12}   {a - b:+.1f} pts" if a is not None and b is not None else f"  {label:22} n/a")

    # Volume vs price
    if cur["units"] and base["units"]:
        p_now, p_before = cur["net_sales"] / cur["units"], base["net_sales"] / base["units"]
        vol = (cur["units"] - base["units"]) * p_before
        price = (p_now - p_before) * cur["units"]
        print(f"\nAverage price {p_now:,.2f} vs {p_before:,.2f} {ccy}")
        print(f"  Net sales change {fmt(cur['net_sales'] - base['net_sales'], ccy)} = volume {fmt(vol, ccy)} + price {fmt(price, ccy)}")

    # Bridge: every line's effect on net profit. Costs are compared by magnitude.
    lines = [
        ("Net sales", cur["net_sales"] - base["net_sales"]),
        ("COGS", -(abs(cur["cogs"] or 0) - abs(base["cogs"] or 0))),
        ("GM1 adjustment (residual)", cur["gm1_adjustment"] - base["gm1_adjustment"]),
        ("Refunds", -(abs(cur["refunds"] or 0) - abs(base["refunds"] or 0))),
        ("FBA fees", -(abs(cur["fba"] or 0) - abs(base["fba"] or 0))),
        ("Referral fees", -(abs(cur["referral"] or 0) - abs(base["referral"] or 0))),
        ("Storage fees", -(abs(cur["storage"] or 0) - abs(base["storage"] or 0))),
        ("Other Amazon fees", -(abs(cur["other_fees"] or 0) - abs(base["other_fees"] or 0))),
        ("Unitemized fees (residual)", cur["fees_unitemized"] - base["fees_unitemized"]),
        ("Promotions", -(abs(cur["promotions"] or 0) - abs(base["promotions"] or 0))),
        ("Advertising", -(abs(cur["ads"] or 0) - abs(base["ads"] or 0))),
        ("Other income (residual)", cur["other_income"] - base["other_income"]),
    ]
    print(f"\nProfit bridge: {fmt(base['net_profit'], ccy)} -> {fmt(cur['net_profit'], ccy)} ({fmt(d_profit, ccy)})")
    for label, eff in sorted(lines, key=lambda x: abs(x[1]), reverse=True):
        share = pct(eff, abs(d_profit)) if d_profit else None
        print(f"  {label:28}{fmt(eff, ccy):>14}   {fmt_pct(share) if share is not None else ''}")
    total = sum(e for _, e in lines)
    gap = total - d_profit
    print(f"  {'= sum of effects':28}{fmt(total, ccy):>14}   bridge {'CLOSES' if abs(gap) < max(1.0, abs(d_profit) * 0.001) else f'DOES NOT CLOSE (gap {gap:,.2f})'}")

    # Cost lines as % of net sales: the "is it rate or volume" view.
    print("\nCost lines as % of net sales")
    for label, k in (("COGS", "cogs"), ("FBA", "fba"), ("Referral", "referral"), ("Storage", "storage"),
                     ("Other fees", "other_fees"), ("Promotions", "promotions"), ("Refunds", "refunds"), ("Ads (TACOS)", "ads")):
        a = pct(abs(cur[k] or 0), cur["net_sales"])
        b = pct(abs(base[k] or 0), base["net_sales"])
        print(f"  {label:14}{fmt_pct(a):>9}{fmt_pct(b):>9}   {a - b:+.2f} pts")

    # Refund echo check
    if cur["units"] and base["units"]:
        print(f"\nRefund rate (units) {fmt_pct(pct(cur['units_refunded'], cur['units']))} vs {fmt_pct(pct(base['units_refunded'], base['units']))}")
    if args.prior_sales:
        echo = abs(base["refunds"] or 0) / args.prior_sales * 100
        print(f"  Baseline refunds as % of the PRIOR periods' average sales: {echo:.1f}%. If the window's rate is near this, the rise is the echo of earlier sales.")

    # Data quality
    print("\nData quality")
    print(f"  COGS coverage {fmt_pct(cur['cogs_coverage'])} vs {fmt_pct(base['cogs_coverage'])}"
          + ("   <- differs: part of the profit change is missing COGS" if cur["cogs_coverage"] != base["cogs_coverage"] else ""))
    for n in cur["notes"]:
        print(f"  window note: {n}")
    for n in base["notes"]:
        print(f"  baseline note: {n}")


if __name__ == "__main__":
    main()
