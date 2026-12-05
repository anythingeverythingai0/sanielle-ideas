#!/usr/bin/env python3
"""Two-pass EBU R128 loudness normalization with ffmpeg, then a verify pass.

Presets (from SB Episode Editor's style.md):
  video  -> -14 LUFS integrated, true peak -1.0 dBTP (YouTube / Shorts / Reels)
  audio  -> -16 LUFS integrated, true peak -1.0 dBTP (Spotify / Apple master)

Usage:
  loudnorm.py INPUT OUTPUT [--preset video|audio] [--lufs N] [--tp N] [--lra N]
Video streams are copied untouched; only audio is re-encoded (AAC 192k for
.mp4/.mov/.m4a, 24-bit PCM for .wav, MP3 192k for .mp3).
Prints a JSON report: before/after loudness and pass/fail against the target.
"""
import argparse, json, re, subprocess, sys

PRESETS = {"video": (-14.0, -1.0), "audio": (-16.0, -1.0)}

def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        sys.exit(f"ffmpeg failed:\n{p.stderr[-2000:]}")
    return p.stderr

def measure(path, i, tp, lra):
    err = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vn", "-af",
               f"loudnorm=I={i}:TP={tp}:LRA={lra}:print_format=json", "-f", "null", "-"])
    return json.loads(err[err.rindex("{"):err.rindex("}") + 1])

def ebur128(path):
    err = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vn", "-af",
               "ebur128=peak=true", "-f", "null", "-"])
    summ = err[err.rindex("Summary:"):]
    I = float(re.search(r"I:\s+(-?[\d.]+) LUFS", summ).group(1))
    LRA = float(re.search(r"LRA:\s+(-?[\d.]+) LU", summ).group(1))
    m = re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", summ)
    TP = float(m.group(1)) if m else None
    return {"integrated_lufs": I, "lra_lu": LRA, "true_peak_dbtp": TP}

def audio_codec(out):
    ext = out.lower().rsplit(".", 1)[-1]
    if ext == "wav": return ["-c:a", "pcm_s24le"]
    if ext == "mp3": return ["-c:a", "libmp3lame", "-b:a", "192k"]
    return ["-c:a", "aac", "-b:a", "192k"]

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input"); ap.add_argument("output")
    ap.add_argument("--preset", choices=PRESETS, default="video")
    ap.add_argument("--lufs", type=float); ap.add_argument("--tp", type=float)
    ap.add_argument("--lra", type=float, default=11.0)
    ap.add_argument("--rate", default="48000", help="output sample rate (default 48000)")
    ap.add_argument("--tolerance", type=float, default=1.0, help="allowed LU off target")
    a = ap.parse_args()
    i, tp = PRESETS[a.preset]
    i = a.lufs if a.lufs is not None else i
    tp = a.tp if a.tp is not None else tp
    m = measure(a.input, i, tp, a.lra)
    af = (f"loudnorm=I={i}:TP={tp}:LRA={a.lra}:measured_I={m['input_i']}:measured_TP={m['input_tp']}"
          f":measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    run(["ffmpeg", "-hide_banner", "-y", "-i", a.input, "-map", "0:v?", "-map", "0:a", "-c:v", "copy",
         "-af", af, "-ar", a.rate, *audio_codec(a.output), a.output])
    after = ebur128(a.output)
    ok = abs(after["integrated_lufs"] - i) <= a.tolerance and (after["true_peak_dbtp"] is None or after["true_peak_dbtp"] <= tp + 0.5)
    print(json.dumps({"input": a.input, "output": a.output, "target_lufs": i, "target_tp": tp,
                      "before_lufs": float(m["input_i"]), "before_tp": float(m["input_tp"]),
                      "after": after, "pass": ok}, indent=2))
    sys.exit(0 if ok else 2)

if __name__ == "__main__":
    main()
