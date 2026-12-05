#!/usr/bin/env python3
"""Which bills are due soon, and what the month costs (Bill Watcher's daily / monthly check).

bills.csv columns: name,amount,due_day,frequency[,last_amount]
  frequency: monthly | yearly:MM (e.g. yearly:03) | weekly:DOW (mon..sun) | biweekly:YYYY-MM-DD (a known due date)
  last_amount (optional): the previous charge, to flag price increases

Usage:
  bills_due.py bills.csv [--days 3] [--today YYYY-MM-DD] [--balance 250.00] [--month-summary]
Prints nothing and exits 0 when nothing is due (so a routine can stay quiet).
Exit 1 when something is due or a price went up (something to tell her about).
Read-only: it reads a CSV, it never touches any account.
"""
import argparse, calendar, csv, datetime as dt, sys

DOW = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]

def due_dates(row, start, end):
    f = (row.get("frequency") or "monthly").strip().lower(); out = []
    d = start
    while d <= end:
        if f == "monthly":
            day = min(int(row["due_day"]), calendar.monthrange(d.year, d.month)[1])
            if d.day == day: out.append(d)
        elif f.startswith("yearly:"):
            m = int(f.split(":")[1]); day = min(int(row["due_day"]), calendar.monthrange(d.year, m)[1])
            if d.month == m and d.day == day: out.append(d)
        elif f.startswith("weekly:"):
            if d.weekday() == DOW.index(f.split(":")[1][:3]): out.append(d)
        elif f.startswith("biweekly:"):
            if (d - dt.date.fromisoformat(f.split(":")[1])).days % 14 == 0: out.append(d)
        else:
            sys.exit(f"unknown frequency '{f}' for {row['name']}")
        d += dt.timedelta(days=1)
    return out

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("bills"); ap.add_argument("--days", type=int, default=3)
    ap.add_argument("--today", default=dt.date.today().isoformat()); ap.add_argument("--balance", type=float)
    ap.add_argument("--month-summary", action="store_true")
    a = ap.parse_args()
    today = dt.date.fromisoformat(a.today); rows = list(csv.DictReader(open(a.bills)))
    if a.month_summary:
        first = today.replace(day=1); last = today.replace(day=calendar.monthrange(today.year, today.month)[1])
        items = [(d, r) for r in rows for d in due_dates(r, first, last)]
        total = sum(float(r["amount"]) for _, r in items)
        print(f"Bills for {today:%B %Y}: {len(items)} charges, total ${total:,.2f}")
        for d, r in sorted(items, key=lambda x: x[0]): print(f"  {d:%b %d}  {r['name']:<24} ${float(r['amount']):,.2f}")
        return
    due = sorted(((d, r) for r in rows for d in due_dates(r, today, today + dt.timedelta(days=a.days))), key=lambda x: x[0])
    ups = [r for r in rows if r.get("last_amount") and float(r["amount"]) > float(r["last_amount"])]
    if not due and not ups: return
    total = sum(float(r["amount"]) for _, r in due)
    if due:
        print(f"Due in the next {a.days} days: ${total:,.2f}")
        for d, r in due:
            print(f"  {d:%a %b %d}  {r['name']:<24} ${float(r['amount']):,.2f}")
        if a.balance is not None:
            print(f"  Balance ${a.balance:,.2f} " + ("covers it" if a.balance >= total else f"is short by ${total - a.balance:,.2f}"))
    for r in ups:
        print(f"  Price up: {r['name']} ${float(r['last_amount']):,.2f} -> ${float(r['amount']):,.2f}")
    sys.exit(1)

if __name__ == "__main__":
    main()
