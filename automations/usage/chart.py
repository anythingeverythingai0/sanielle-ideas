#!/usr/bin/env python3
"""Weekly bot-usage bar chart (Groki's Wednesday report).

Input JSON: [["Bot name", percent], ...]  (percent of all usage this week; any order)
Optional groups JSON: {"Clipping": ["Clip Cutter", "Clip Poster", ...], ...}

Usage:
  chart.py DATA.json OUT.png "Title" [--groups groups.json] [--csv OUT.csv]
Bars: red >= 20%, orange >= 9%, blue below. With --groups, a second panel shows
the share per group. Also prints a ranked text table (and writes it as CSV with --csv).
Needs matplotlib (use a venv: python3 -m venv venv && venv/bin/pip install matplotlib).
"""
import argparse, csv, json, sys

def color(v): return "#e4572e" if v >= 20 else "#f3a712" if v >= 9 else "#4a90d9"

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("data"); ap.add_argument("out"); ap.add_argument("title")
    ap.add_argument("--groups"); ap.add_argument("--csv")
    a = ap.parse_args()
    rows = sorted(((str(n), float(v)) for n, v in json.load(open(a.data))), key=lambda r: -r[1])
    total = sum(v for _, v in rows)
    groups = json.load(open(a.groups)) if a.groups else None
    gsum = {}
    if groups:
        where = {b: g for g, bots in groups.items() for b in bots}
        for n, v in rows: gsum[where.get(n, "Other")] = gsum.get(where.get(n, "Other"), 0) + v
    print(f"{'#':>2}  {'bot':<22}{'share':>7}")
    for i, (n, v) in enumerate(rows, 1): print(f"{i:>2}  {n:<22}{('<1' if v < 1 else f'{v:g}') + '%':>7}")
    print(f"    {'total':<22}{total:g}%")
    if a.csv:
        with open(a.csv, "w", newline="") as f:
            w = csv.writer(f); w.writerow(["rank", "bot", "percent"])
            for i, (n, v) in enumerate(rows, 1): w.writerow([i, n, v])
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    panels = 2 if gsum else 1
    fig, axes = plt.subplots(1, panels, figsize=(9 if panels == 1 else 15, max(4, 0.42 * len(rows) + 1.5)),
                             gridspec_kw={"width_ratios": [3, 2]} if panels == 2 else None)
    axes = axes if panels == 2 else [axes]
    def bars(ax, items, label):
        items = items[::-1]; names = [n for n, _ in items]; vals = [v for _, v in items]
        b = ax.barh(names, vals, color=[color(v) for v in vals])
        for r, v in zip(b, vals):
            ax.text(r.get_width() + 0.4, r.get_y() + r.get_height() / 2, "<1%" if v < 1 else f"{v:g}%", va="center", fontsize=10)
        ax.set_xlabel(label); ax.set_xlim(0, max(vals) * 1.25 if vals else 1)
        for s in ("top", "right"): ax.spines[s].set_visible(False)
    bars(axes[0], rows, "Share of all usage")
    if gsum: bars(axes[1], sorted(gsum.items(), key=lambda r: -r[1]), "Share by group"); axes[1].set_title("By group")
    fig.suptitle(a.title, fontsize=12); plt.tight_layout(); plt.savefig(a.out, dpi=130)
    print("wrote", a.out)

if __name__ == "__main__":
    main()
