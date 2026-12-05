#!/usr/bin/env python3
"""Quick technical report on an episode or reference video (from SB Episode Editor's an.sh).

Measures: duration, integrated loudness / LRA / true peak, silences (pauses),
and scene cuts (shot changes) with average shot length and cuts per minute.

Usage:
  media_report.py INPUT [--silence-db -45] [--silence-min 0.4] [--scene 0.30] [--json out.json]
"""
import argparse, json, re, subprocess, sys

def ff(args):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *args], capture_output=True, text=True)
    if p.returncode != 0: sys.exit(p.stderr[-1500:])
    return p.stderr

def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True).stdout.strip()
    return float(out)

def has_stream(path, kind):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", kind, "-show_entries", "stream=index",
                          "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip()
    return bool(out)

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input"); ap.add_argument("--silence-db", type=float, default=-45)
    ap.add_argument("--silence-min", type=float, default=0.4); ap.add_argument("--scene", type=float, default=0.30)
    ap.add_argument("--json")
    a = ap.parse_args()
    rep = {"file": a.input, "duration_s": round(duration(a.input), 2)}
    if has_stream(a.input, "a"):
        e = ff(["-i", a.input, "-vn", "-af", f"ebur128=peak=true,silencedetect=noise={a.silence_db}dB:d={a.silence_min}", "-f", "null", "-"])
        s = e[e.rindex("Summary:"):]
        rep["integrated_lufs"] = float(re.search(r"I:\s+(-?[\d.]+) LUFS", s).group(1))
        rep["lra_lu"] = float(re.search(r"LRA:\s+(-?[\d.]+) LU", s).group(1))
        pk = re.search(r"Peak:\s+(-?[\d.]+) dBFS", s); rep["true_peak_dbtp"] = float(pk.group(1)) if pk else None
        starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", e)]
        durs = [float(x) for x in re.findall(r"silence_duration: ([\d.]+)", e)]
        rep["silences"] = [{"start": round(st, 2), "dur": round(d, 2)} for st, d in zip(starts, durs)]
        rep["silence_total_s"] = round(sum(durs), 2)
    if has_stream(a.input, "v"):
        e = ff(["-i", a.input, "-an", "-vf", f"fps=12,scale=320:-2,select='gt(scene,{a.scene})',showinfo", "-f", "null", "-"])
        cuts = [round(float(x), 2) for x in re.findall(r"pts_time:([\d.]+)", e)]
        rep["scene_cuts"] = cuts
        mins = rep["duration_s"] / 60
        rep["cuts_per_min"] = round(len(cuts) / mins, 2) if mins else 0
        rep["avg_shot_s"] = round(rep["duration_s"] / (len(cuts) + 1), 2)
    txt = json.dumps(rep, indent=2)
    if a.json: open(a.json, "w").write(txt)
    print(txt)

if __name__ == "__main__":
    main()
