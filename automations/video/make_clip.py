#!/usr/bin/env python3
"""Cut a clip out of a long video and reframe it (9:16 vertical by default).

One clip:
  make_clip.py SOURCE START END OUTPUT [--aspect 9:16|16:9|1:1|4:5]
               [--mode crop|fit-blur] [--focus 0.5] [--ass captions.ass]
               [--lufs -14] [--fps 30]
Many clips from one source (CSV with header: name,start,end[,focus,mode,ass]):
  make_clip.py SOURCE --list clips.csv --outdir DIR

START/END accept seconds (75.5) or timestamps (1:15.5, 0:01:15.5).
  crop      fill the frame, cutting the sides; --focus 0..1 picks where (0=left, 1=right)
  fit-blur  whole picture, with a blurred copy of itself filling the bars
Audio is two-pass loudness-normalized to --lufs (default -14, true peak -1).
Use --lufs none to keep the original level.
Output: H.264 yuv420p Rec.709, AAC 192k 48 kHz, +faststart.
"""
import argparse, csv, json, os, subprocess, sys

ASPECTS = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080), "4:5": (1080, 1350)}

def secs(t):
    t = str(t).strip(); parts = t.split(":"); v = 0.0
    for p in parts: v = v * 60 + float(p)
    return v

def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode: sys.exit("ffmpeg failed:\n" + p.stderr[-2000:])
    return p.stderr

def has_audio(src):
    return bool(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                                "-of", "csv=p=0", src], capture_output=True, text=True).stdout.strip())

def vfilter(W, H, mode, focus, ass):
    if mode == "fit-blur":
        f = (f"[0:v]split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:3,eq=brightness=-0.08[bg];"
             f"[b]scale={W}:{H}:force_original_aspect_ratio=decrease[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2")
    else:
        f = (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,"
             f"crop={W}:{H}:(iw-{W})*{focus}:(ih-{H})/2")
    f += ",setsar=1"
    if ass:
        p = os.path.abspath(ass).replace(":", "\\:").replace("'", "\\'")
        fd = os.path.expanduser("~/.fonts")
        f += f",ass='{p}'" + (f":fontsdir='{fd}'" if os.path.isdir(fd) else "")
    return f + ",setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709,format=yuv420p[v]"

def make(src, start, end, out, aspect="9:16", mode="crop", focus=0.5, ass=None, lufs="-14", fps="30"):
    W, H = ASPECTS[aspect]; ss, to = secs(start), secs(end)
    if to <= ss: sys.exit(f"{out}: END must be after START")
    audio = has_audio(src)
    af = []
    if audio:
        af = ["-map", "0:a:0", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
        if str(lufs).lower() != "none":
            I = float(lufs)
            e = run(["ffmpeg", "-hide_banner", "-nostats", "-ss", str(ss), "-to", str(to), "-i", src, "-vn",
                     "-af", f"loudnorm=I={I}:TP=-1:LRA=11:print_format=json", "-f", "null", "-"])
            m = json.loads(e[e.rindex("{"):e.rindex("}") + 1])
            af += ["-af", f"loudnorm=I={I}:TP=-1:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}"
                          f":measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"]
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    run(["ffmpeg", "-hide_banner", "-y", "-ss", str(ss), "-to", str(to), "-i", src,
         "-filter_complex", vfilter(W, H, mode, float(focus), ass), "-map", "[v]", *af,
         "-r", str(fps), "-c:v", "libx264", "-preset", "medium", "-crf", "18",
         "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
         "-movflags", "+faststart", out])
    print(f"wrote {out} ({to - ss:.1f}s, {W}x{H}, {mode})")

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source"); ap.add_argument("start", nargs="?"); ap.add_argument("end", nargs="?")
    ap.add_argument("output", nargs="?")
    ap.add_argument("--list"); ap.add_argument("--outdir", default=".")
    ap.add_argument("--aspect", choices=ASPECTS, default="9:16")
    ap.add_argument("--mode", choices=["crop", "fit-blur"], default="crop")
    ap.add_argument("--focus", type=float, default=0.5); ap.add_argument("--ass")
    ap.add_argument("--lufs", default="-14"); ap.add_argument("--fps", default="30")
    a = ap.parse_args()
    if a.list:
        for r in csv.DictReader(open(a.list)):
            name = r["name"] if r["name"].endswith(".mp4") else r["name"] + ".mp4"
            make(a.source, r["start"], r["end"], os.path.join(a.outdir, name), a.aspect,
                 r.get("mode") or a.mode, r.get("focus") or a.focus, r.get("ass") or a.ass, a.lufs, a.fps)
    elif a.start and a.end and a.output:
        make(a.source, a.start, a.end, a.output, a.aspect, a.mode, a.focus, a.ass, a.lufs, a.fps)
    else:
        ap.error("give START END OUTPUT, or --list clips.csv")

if __name__ == "__main__":
    main()
