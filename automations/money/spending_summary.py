#!/usr/bin/env python3
"""Spending by category vs budget, plus possible double charges (Money Tracker's weekly check-in).

transactions.csv columns: date,description,amount[,category]
  amount: positive = money spent (use --negative-spend if your export shows spending as negative)
  category: optional; when blank, rules.csv (pattern,category) is used (case-insensitive substring match)
budget.csv columns: category,monthly_budget

Usage:
  spending_summary.py transactions.csv --budget budget.csv [--rules rules.csv]
                      [--from YYYY-MM-DD] [--to YYYY-MM-DD] [--negative-spend] [--dup-days 3]
Prints a table (spent, budget for the period, left) and a list of likely duplicates:
same description and amount within --dup-days days. Read-only.
"""
import argparse, calendar, csv, datetime as dt, re
from collections import defaultdict

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("transactions"); ap.add_argument("--budget", required=True); ap.add_argument("--rules")
    ap.add_argument("--from", dest="frm"); ap.add_argument("--to")
    ap.add_argument("--negative-spend", action="store_true"); ap.add_argument("--dup-days", type=int, default=3)
    a = ap.parse_args()
    rules = [(r["pattern"].lower(), r["category"]) for r in csv.DictReader(open(a.rules))] if a.rules else []
    budget = {r["category"]: float(r["monthly_budget"]) for r in csv.DictReader(open(a.budget))}
    tx = []
    for r in csv.DictReader(open(a.transactions)):
        d = dt.date.fromisoformat(r["date"][:10]); amt = float(r["amount"].replace("$", "").replace(",", ""))
        if a.negative_spend: amt = -amt
        if a.frm and d < dt.date.fromisoformat(a.frm): continue
        if a.to and d > dt.date.fromisoformat(a.to): continue
        cat = (r.get("category") or "").strip()
        if not cat:
            cat = next((c for p, c in rules if p in r["description"].lower()), "Uncategorized")
        tx.append((d, r["description"].strip(), amt, cat))
    if not tx: print("no transactions in range"); return
    start = dt.date.fromisoformat(a.frm) if a.frm else min(t[0] for t in tx)
    end = dt.date.fromisoformat(a.to) if a.to else max(t[0] for t in tx)
    days = (end - start).days + 1
    mdays = calendar.monthrange(start.year, start.month)[1]
    frac = min(days / mdays, 1.0)
    spent = defaultdict(float); refunds = 0.0
    for d, desc, amt, cat in tx:
        if amt > 0: spent[cat] += amt
        else: refunds += -amt
    print(f"Spending {start} to {end} ({days} days; budget pro-rated to {frac:.0%} of a month)")
    print(f"{'category':<18}{'spent':>10}{'budget':>10}{'left':>10}")
    for cat in sorted(set(spent) | set(budget), key=lambda c: -spent.get(c, 0)):
        b = budget.get(cat, 0) * frac; s = spent.get(cat, 0)
        flag = "  OVER" if budget.get(cat) is not None and s > b else ""
        print(f"{cat:<18}{s:>10,.2f}{b:>10,.2f}{b - s:>10,.2f}{flag}")
    print(f"{'total':<18}{sum(spent.values()):>10,.2f}{sum(budget.values()) * frac:>10,.2f}")
    if refunds: print(f"refunds/credits: {refunds:,.2f}")
    norm = lambda s: re.sub(r"[^a-z]", "", s.lower())
    dups = []
    srt = sorted(tx)
    for i, (d, desc, amt, _) in enumerate(srt):
        for d2, desc2, amt2, _ in srt[i + 1:]:
            if (d2 - d).days > a.dup_days: break
            if amt > 0 and amt == amt2 and norm(desc) == norm(desc2):
                dups.append((d, d2, desc, amt))
    if dups:
        print("possible double charges:")
        for d, d2, desc, amt in dups: print(f"  {desc} {amt:,.2f} on {d} and {d2}")

if __name__ == "__main__":
    main()
