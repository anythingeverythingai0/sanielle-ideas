#!/usr/bin/env python3
"""Add a dated idea to the sanielle-ideas repo, in the right area's ideas.md.

Entry format:  - YYYY-MM-DD — Title. The idea in a few lines.

Usage:
  add_idea.py REPO_DIR AREA "Title" "The idea in a few lines." [--date YYYY-MM-DD]
  add_idea.py REPO_DIR --list            # show the areas (folders with ideas.md)
AREA is a folder name such as archives-y2k, sb-podcast, marvel-channel,
tiktok-personal, clipping, misc. Unknown areas are refused (so nothing lands in a
typo folder); add --new-area to create one on purpose.
Skips exact duplicates (same title on the same date). Does not commit or push;
the calling bot commits.
"""
import argparse, datetime, os, re, sys

def areas(repo):
    return sorted(d for d in os.listdir(repo) if os.path.isfile(os.path.join(repo, d, "ideas.md")))

def one_line(s):
    return re.sub(r"\s+", " ", s).strip()

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo"); ap.add_argument("area", nargs="?"); ap.add_argument("title", nargs="?")
    ap.add_argument("idea", nargs="?"); ap.add_argument("--date", default=datetime.date.today().isoformat())
    ap.add_argument("--list", action="store_true"); ap.add_argument("--new-area", action="store_true")
    a = ap.parse_args()
    if a.list:
        print("\n".join(areas(a.repo))); return
    if not (a.area and a.title and a.idea): ap.error("need AREA, Title and idea text")
    datetime.date.fromisoformat(a.date)
    path = os.path.join(a.repo, a.area, "ideas.md")
    if not os.path.isfile(path):
        if not a.new_area:
            sys.exit(f"unknown area '{a.area}'. Known: {', '.join(areas(a.repo))} (use --new-area to create it)")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "w").write(f"# {a.area} ideas\n\n")
    title = one_line(a.title).rstrip(".")
    entry = f"- {a.date} — {title}. {one_line(a.idea)}"
    text = open(path, encoding="utf-8").read()
    if f"- {a.date} — {title}." in text:
        print(f"already there, skipped: {entry}"); return
    if not text.endswith("\n"): text += "\n"
    open(path, "w", encoding="utf-8").write(text + entry + "\n")
    print(f"added to {a.area}/ideas.md: {entry}")

if __name__ == "__main__":
    main()
