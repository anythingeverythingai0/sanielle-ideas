#!/usr/bin/env python3
"""Make a normal-screen (SDR, Rec.709) copy of an iPhone HDR video (HLG or PQ / Dolby Vision base).

Usage: sdr_copy.py INPUT OUTPUT.mp4 [--tonemap hable|mobius|reinhard] [--crf 18] [--force]
If the input is already SDR it says so and stops (use --force to re-encode anyway).
Audio is copied. Output: H.264 8-bit yuv420p, bt709 tags, +faststart.
"""
import argparse, json, subprocess, sys

def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=color_transfer,color_primaries,color_space,pix_fmt", "-of", "json", path],
                         capture_output=True, text=True).stdout
    return json.loads(out)["streams"][0]

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input"); ap.add_argument("output")
    ap.add_argument("--tonemap", default="hable", choices=["hable", "mobius", "reinhard"])
    ap.add_argument("--crf", default="18"); ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    s = probe(a.input); trc = s.get("color_transfer", "unknown")
    hdr = trc in ("arib-std-b67", "smpte2084")
    if not hdr and not a.force:
        print(f"{a.input} is already SDR (transfer={trc}); nothing to do"); return
    tin = "arib-std-b67" if trc == "arib-std-b67" else "smpte2084" if trc == "smpte2084" else "bt709"
    pin = s.get("color_primaries") if s.get("color_primaries") not in (None, "unknown") else ("bt2020" if hdr else "bt709")
    min_ = s.get("color_space") if s.get("color_space") not in (None, "unknown") else ("bt2020nc" if hdr else "bt709")
    vf = (f"zscale=tin={tin}:pin={pin}:min={min_}:t=linear:npl=100,format=gbrpf32le,"
          f"zscale=p=bt709,tonemap={a.tonemap}:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p")
    if not hdr: vf = "format=yuv420p"
    p = subprocess.run(["ffmpeg", "-hide_banner", "-y", "-i", a.input, "-map", "0:v:0", "-map", "0:a?",
                        "-vf", vf, "-c:v", "libx264", "-crf", a.crf, "-preset", "medium",
                        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                        "-c:a", "copy", "-movflags", "+faststart", a.output], capture_output=True, text=True)
    if p.returncode: sys.exit(p.stderr[-2000:])
    print(f"wrote {a.output} (from {trc} -> bt709, tonemap={a.tonemap})")

if __name__ == "__main__":
    main()
