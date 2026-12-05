#!/usr/bin/env python3
"""Clip tracker for the Clipping crew (/workspace/clips/tracker.csv format).

Columns: clip,platform,link,campaign,views,estimated_payout,submitted
campaigns.csv (optional) columns: campaign,cpm,min_views,max_payout
  cpm = dollars per 1,000 views; min_views = views needed before it pays; max_payout = cap per clip (blank = none)

Usage:
  tracker.py TRACKER.csv add CLIP PLATFORM [--link URL] [--campaign NAME]
  tracker.py TRACKER.csv views CLIP PLATFORM VIEWS [--campaigns campaigns.csv]
  tracker.py TRACKER.csv submitted CLIP PLATFORM [--date YYYY-MM-DD]
  tracker.py TRACKER.csv summary [--campaigns campaigns.csv]
Only edits the local CSV. It never posts or submits anything.
"""
import argparse, csv, datetime as dt, os, sys
COLS = ["clip", "platform", "link", "campaign", "views", "estimated_payout", "submitted"]

def load(path):
    if not os.path.exists(path): return []
    return list(csv.DictReader(open(path, newline="")))

def save(path, rows):
    tmp = path + ".tmp"
    with open(tmp, "w", newline="") as f:
        w = csv.DictWriter(f, COLS); w.writeheader(); w.writerows({c: r.get(c, "") for c in COLS} for r in rows)
    os.replace(tmp, path)

def payout(views, camp):
    if not camp: return ""
    cpm = float(camp["cpm"] or 0); mn = int(float(camp.get("min_views") or 0)); cap = camp.get("max_payout")
    if views < mn: return "0.00"
    p = views / 1000 * cpm
    if cap: p = min(p, float(cap))
    return f"{p:.2f}"

def find(rows, clip, platform):
    for r in rows:
        if r["clip"] == clip and r["platform"].lower() == platform.lower(): return r
    sys.exit(f"no row for {clip} on {platform}")

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tracker"); ap.add_argument("cmd", choices=["add", "views", "submitted", "summary"])
    ap.add_argument("args", nargs="*"); ap.add_argument("--link", default=""); ap.add_argument("--campaign", default="")
    ap.add_argument("--campaigns"); ap.add_argument("--date", default=dt.date.today().isoformat())
    a = ap.parse_args()
    rows = load(a.tracker)
    camps = {c["campaign"]: c for c in csv.DictReader(open(a.campaigns))} if a.campaigns else {}
    if a.cmd == "add":
        clip, platform = a.args[:2]
        if any(r["clip"] == clip and r["platform"].lower() == platform.lower() for r in rows):
            print(f"already tracked: {clip} on {platform}"); return
        rows.append({"clip": clip, "platform": platform, "link": a.link, "campaign": a.campaign,
                     "views": "0", "estimated_payout": "", "submitted": ""})
        save(a.tracker, rows); print(f"added {clip} on {platform}")
    elif a.cmd == "views":
        clip, platform, views = a.args[:3]; r = find(rows, clip, platform)
        r["views"] = str(int(views.replace(",", ""))); r["estimated_payout"] = payout(int(r["views"]), camps.get(r["campaign"]))
        save(a.tracker, rows); print(f"{clip} on {platform}: {r['views']} views, est ${r['estimated_payout'] or '?'}")
    elif a.cmd == "submitted":
        clip, platform = a.args[:2]; r = find(rows, clip, platform); r["submitted"] = a.date
        save(a.tracker, rows); print(f"marked {clip} on {platform} submitted {a.date}")
    else:
        for r in rows:
            if camps.get(r["campaign"]): r["estimated_payout"] = payout(int(r["views"] or 0), camps[r["campaign"]])
        tv = sum(int(r["views"] or 0) for r in rows); tp = sum(float(r["estimated_payout"] or 0) for r in rows)
        print(f"{len(rows)} posts, {tv:,} views, est ${tp:,.2f}")
        by = {}
        for r in rows:
            k = r["campaign"] or "(no campaign)"; v, p, n = by.get(k, (0, 0.0, 0))
            by[k] = (v + int(r["views"] or 0), p + float(r["estimated_payout"] or 0), n + 1)
        for k, (v, p, n) in sorted(by.items(), key=lambda x: -x[1][1]):
            print(f"  {k:<28} {n:>3} posts {v:>10,} views  est ${p:,.2f}")
        unsub = [r for r in rows if not r["submitted"] and r["campaign"]]
        if unsub: print(f"  not yet submitted: {', '.join(r['clip'] + '/' + r['platform'] for r in unsub)}")

if __name__ == "__main__":
    main()
