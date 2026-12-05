#!/usr/bin/env python3
"""Turn a transcript into a styled .ass caption file (Sanielle's house style).

Input: an .srt file, or the .json that sbpodcast/tools/transcribe.py writes
(list of segments with word timestamps: [{"start","end","text","words":[{"w","s","e"}]}]).

House style (from Sani TikTok / Clip Cutter edits):
  * captions: TikTok Sans SemiBold, white, thin black outline, near the bottom
  * standalone "i" (and i'm, i'll, i've, i'd) is always capitalized to "I"
  * optional big bold title (TikTok Sans Black) at the top for the first N seconds
  * vertical 1080x1920 keeps captions above the TikTok/Reels button area

Usage:
  captions.py TRANSCRIPT OUT.ass [--res 1080x1920|1920x1080] [--words 3]
              [--title "BIG TITLE"] [--title-until 3.0] [--case asis|upper|lower]
              [--offset START_SECONDS] [--end END_SECONDS]
  --offset/--end keep only captions inside a clip window and shift them so the
  clip starts at 0 (use the same start/end you cut the clip with).
Burn with: burn_captions.py VIDEO OUT.ass OUTPUT.mp4  (or make_clip.py --ass)
"""
import argparse, json, re, sys

FONT = "TikTok Sans 36pt SemiBold"
TITLE_FONT = "TikTok Sans 36pt Black"

def fix_i(text):
    return re.sub(r"\bi\b", "I", text)

def srt_time(t):
    h, m, rest = t.strip().replace(".", ",").split(":"); s, ms = rest.split(",")
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000

def read_srt(path):
    blocks = re.split(r"\n\s*\n", open(path, encoding="utf-8-sig").read().strip())
    out = []
    for b in blocks:
        lines = [l for l in b.splitlines() if l.strip()]
        tl = next((i for i, l in enumerate(lines) if "-->" in l), None)
        if tl is None: continue
        a, b2 = lines[tl].split("-->")
        out.append({"start": srt_time(a), "end": srt_time(b2), "text": " ".join(lines[tl + 1:]), "words": []})
    return out

def words_from(segs):
    """Flatten into (start, end, word). Segments without word timings are spread by word length."""
    ws = []
    for s in segs:
        if s.get("words"):
            ws += [(w["s"], w["e"], w["w"].strip()) for w in s["words"] if w["w"].strip()]
        else:
            toks = s["text"].split()
            if not toks: continue
            L = [len(t) + 1 for t in toks]; T = sum(L); t = s["start"]
            for tok, l in zip(toks, L):
                d = (s["end"] - s["start"]) * l / T; ws.append((t, t + d, tok)); t += d
    return ws

def group(ws, n):
    out, cur = [], []
    for w in ws:
        cur.append(w)
        if len(cur) >= n or w[2][-1:] in ".?!,":
            out.append(cur); cur = []
    if cur: out.append(cur)
    return [(g[0][0], g[-1][1], " ".join(x[2] for x in g)) for g in out]

def ts(t):
    t = max(t, 0); cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"

def esc(t):
    return t.replace("\\", "\\\\").replace("{", "(").replace("}", ")").replace("\n", "\\N")

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("transcript"); ap.add_argument("out")
    ap.add_argument("--res", default="1080x1920"); ap.add_argument("--words", type=int, default=3)
    ap.add_argument("--title"); ap.add_argument("--title-until", type=float, default=3.0)
    ap.add_argument("--case", choices=["asis", "upper", "lower"], default="asis")
    ap.add_argument("--offset", type=float, default=0.0); ap.add_argument("--end", type=float)
    ap.add_argument("--font", default=FONT); ap.add_argument("--title-font", default=TITLE_FONT)
    a = ap.parse_args()
    W, H = map(int, a.res.lower().split("x"))
    vertical = H > W
    p = a.transcript
    segs = json.load(open(p)) if p.endswith(".json") else read_srt(p)
    ws = [(s - a.offset, e - a.offset, w) for s, e, w in words_from(segs)
          if s >= a.offset - 0.05 and (a.end is None or e <= a.end + 0.05)]
    caps = group(ws, a.words)
    cap_size = round(H * (0.036 if vertical else 0.059))
    title_size = round(H * (0.05 if vertical else 0.085))
    margin_v = round(H * (0.20 if vertical else 0.035))   # vertical: clear of the app's buttons/caption area
    title_mv = round(H * (0.12 if vertical else 0.035))
    side = round(W * 0.06)
    hdr = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 0",
        "ScaledBorderAndShadow: yes", "", "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Cap,{a.font},{cap_size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,0,0,0,0,100,100,0,0,1,{max(2, cap_size // 20)},1,2,{side},{side},{margin_v},1",
        f"Style: Title,{a.title_font},{title_size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,0,0,0,0,100,100,0,0,1,{max(4, title_size // 14)},2,8,{side},{side},{title_mv},1",
        "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    ev = []
    if a.title:
        ev.append(f"Dialogue: 1,{ts(0)},{ts(a.title_until)},Title,,0,0,0,,{esc(fix_i(a.title))}")
    for s, e, t in caps:
        t = fix_i(t)
        if a.case == "upper": t = t.upper()
        elif a.case == "lower": t = fix_i(t.lower())
        ev.append(f"Dialogue: 0,{ts(s)},{ts(e)},Cap,,0,0,0,,{esc(t)}")
    open(a.out, "w", encoding="utf-8").write("\n".join(hdr + ev) + "\n")
    print(f"wrote {a.out}: {len(caps)} captions" + (", 1 title" if a.title else ""))

if __name__ == "__main__":
    main()
