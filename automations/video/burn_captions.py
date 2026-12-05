#!/usr/bin/env python3
"""Burn an .ass caption file into a video. Audio is copied untouched.

Usage: burn_captions.py VIDEO CAPTIONS.ass OUTPUT.mp4 [--crf 18] [--fontsdir ~/.fonts]
Output: H.264, yuv420p, Rec.709 tags, +faststart (plays everywhere).
"""
import argparse, os, subprocess, sys

def ass_filter(path, fontsdir):
    p = os.path.abspath(path).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
    f = f"ass='{p}'"
    if fontsdir and os.path.isdir(fontsdir):
        f += f":fontsdir='{os.path.abspath(fontsdir)}'"
    return f

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("video"); ap.add_argument("ass"); ap.add_argument("output")
    ap.add_argument("--crf", default="18"); ap.add_argument("--fontsdir", default=os.path.expanduser("~/.fonts"))
    a = ap.parse_args()
    cmd = ["ffmpeg", "-hide_banner", "-y", "-i", a.video, "-map", "0:v", "-map", "0:a?",
           "-vf", ass_filter(a.ass, a.fontsdir) + ",setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709,format=yuv420p",
           "-c:v", "libx264", "-preset", "medium", "-crf", a.crf,
           "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
           "-c:a", "copy", "-movflags", "+faststart", a.output]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode: sys.exit(p.stderr[-2000:])
    print("wrote", a.output)

if __name__ == "__main__":
    main()
