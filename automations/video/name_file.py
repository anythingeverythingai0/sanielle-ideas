#!/usr/bin/env python3
"""Consistent file names for finished edits: "Creator - description - YYYY-MM-DD vN.ext".

Print the next free name in a folder (version auto-bumps):
  name_file.py "Creator" "description" [--date YYYY-MM-DD] [--ext mp4] [--dir FOLDER] [--suffix sdr]
Rename an existing file to the house name (never overwrites):
  name_file.py "Creator" "description" --rename path/to/render.mp4 [--dir FOLDER]
Characters that Drive/Windows/macOS dislike (/ \\ : * ? " < > |) are removed.
--suffix adds a tag after the version, e.g. "... v2 sdr.mp4".
"""
import argparse, datetime, os, re, shutil, sys

BAD = r'[\\/:*?"<>|\x00-\x1f]'

def clean(s):
    s = re.sub(BAD, "", s); s = re.sub(r"\s+", " ", s).strip(" .-")
    if not s: sys.exit("name part is empty after cleaning")
    return s

def next_name(folder, creator, desc, date, ext, suffix):
    base = f"{clean(creator)} - {clean(desc)} - {date}"
    pat = re.compile(re.escape(base) + r" v(\d+)(?: [^.]*)?\.[A-Za-z0-9]+$")
    vs = [int(m.group(1)) for f in (os.listdir(folder) if os.path.isdir(folder) else []) if (m := pat.match(f))]
    v = max(vs, default=0) + 1
    tail = f" {clean(suffix)}" if suffix else ""
    return f"{base} v{v}{tail}.{ext.lstrip('.')}"

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("creator"); ap.add_argument("description")
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    ap.add_argument("--ext"); ap.add_argument("--dir", default="."); ap.add_argument("--suffix")
    ap.add_argument("--rename")
    a = ap.parse_args()
    datetime.date.fromisoformat(a.date)
    ext = a.ext or (os.path.splitext(a.rename)[1] if a.rename else "mp4") or "mp4"
    name = next_name(a.dir, a.creator, a.description, a.date, ext, a.suffix)
    if a.rename:
        dest = os.path.join(a.dir, name)
        if os.path.exists(dest): sys.exit(f"refusing to overwrite {dest}")
        os.makedirs(a.dir, exist_ok=True); shutil.move(a.rename, dest); print(dest)
    else:
        print(name)

if __name__ == "__main__":
    main()
