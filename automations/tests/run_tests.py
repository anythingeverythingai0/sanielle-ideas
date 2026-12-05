#!/usr/bin/env python3
"""End-to-end tests for every script in automations/. Generates its own small sample
media and data in a temp folder (nothing is committed). Run from anywhere:
  python3 automations/tests/run_tests.py [--keep]
Set CHART_PY to a python that has matplotlib for the usage chart test
(default: automations/../usage/venv/bin/python if present, else python3).
"""
import json, os, re, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
PY = sys.executable
T = tempfile.mkdtemp(prefix="automations-test-")
results = []

def sh(cmd, ok_codes=(0,)):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode not in ok_codes:
        raise AssertionError(f"exit {p.returncode}: {' '.join(cmd)}\n{p.stdout[-800:]}\n{p.stderr[-1500:]}")
    return p.stdout

def S(rel): return os.path.join(ROOT, rel)
def P(name): return os.path.join(T, name)

def probe(path, entries, sel="v:0"):
    out = sh(["ffprobe", "-v", "error", "-select_streams", sel, "-show_entries", entries, "-of", "json", path])
    j = json.loads(out); return (j.get("streams") or [{}])[0], j.get("format", {})

def ebur(path):
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    return float(re.search(r"I:\s+(-?[\d.]+) LUFS", e[e.rindex("Summary:"):]).group(1))

def test(name):
    def deco(fn):
        try: fn(); results.append((name, "PASS", ""))
        except Exception as ex: results.append((name, "FAIL", str(ex)[:600]))
        return fn
    return deco

# ---------- sample media ----------
sh(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=1920x1080:rate=30:duration=12",
    "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=12", "-filter:a", "volume=-30dB",
    "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", P("landscape.mp4")])
# 'episode' audio: tone, 2 s of silence, tone at a different level (stand-in for a quiet podcast)
sh(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=f=300:d=4:sample_rate=48000", "-f", "lavfi", "-i",
    "anullsrc=r=48000:cl=mono:d=2", "-f", "lavfi", "-i", "sine=f=500:d=4:sample_rate=48000",
    "-filter_complex", "[0]volume=-26dB[a];[2]volume=-20dB[c];[a][1][c]concat=n=3:v=0:a=1[o]", "-map", "[o]",
    "-c:a", "pcm_s16le", P("episode.wav")])
# scene-change video: 3 solid colours, 2 s each
sh(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=red:s=640x360:d=2:r=30", "-f", "lavfi", "-i",
    "color=blue:s=640x360:d=2:r=30", "-f", "lavfi", "-i", "color=green:s=640x360:d=2:r=30",
    "-filter_complex", "[0][1][2]concat=n=3:v=1:a=0[v]", "-map", "[v]", "-c:v", "libx264", "-preset", "ultrafast", P("scenes.mp4")])
# HLG-tagged HDR sample (10-bit HEVC like an iPhone)
sh(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=30:duration=2",
    "-vf", "setparams=color_primaries=bt2020:color_trc=arib-std-b67:colorspace=bt2020nc,format=yuv420p10le",
    "-c:v", "libx265", "-x265-params", "log-level=error", "-preset", "ultrafast", "-tag:v", "hvc1", P("hlg.mp4")])
open(P("talk.srt"), "w").write("1\n00:00:01,000 --> 00:00:03,000\nso i told her i'm done, i swear\n\n"
                               "2\n00:00:03,500 --> 00:00:05,500\nand then i'll never do it again\n\n"
                               "3\n00:00:09,000 --> 00:00:11,000\nwild ending\n")

@test("video/captions.py")
def _():
    out = sh([PY, S("video/captions.py"), P("talk.srt"), P("cap.ass"), "--title", "the necklace prank", "--words", "3"])
    a = open(P("cap.ass")).read()
    assert "TikTok Sans 36pt SemiBold" in a and "Title" in a, "styles missing"
    caps = [l.split(",", 9)[9] for l in a.splitlines() if l.startswith("Dialogue: 0")]
    assert all(not re.search(r"\bi\b", c) for c in caps), f"lowercase i left: {caps}"
    assert any("I'm" in c for c in caps) and any("I'll" in c for c in caps), caps
    assert "PlayResY: 1920" in a
    # windowed + shifted
    sh([PY, S("video/captions.py"), P("talk.srt"), P("cap_win.ass"), "--offset", "3", "--end", "6"])
    w = [l for l in open(P("cap_win.ass")).read().splitlines() if l.startswith("Dialogue")]
    assert w and all(l.split(",")[1] >= "0:00:00.00" for l in w) and not any("wild" in l for l in w), w
    # transcribe.py JSON format
    json.dump([{"start": 0.5, "end": 2.0, "text": "i like it", "words": [{"w": " i", "s": 0.5, "e": 0.8},
               {"w": " like", "s": 0.8, "e": 1.2}, {"w": " it", "s": 1.2, "e": 2.0}]}], open(P("t.json"), "w"))
    sh([PY, S("video/captions.py"), P("t.json"), P("cap_json.ass"), "--res", "1920x1080"])
    j = open(P("cap_json.ass")).read(); assert "I like it" in j and "PlayResX: 1920" in j

@test("video/make_clip.py (single, crop + captions)")
def _():
    sh([PY, S("video/make_clip.py"), P("landscape.mp4"), "0:02", "8", P("v.mp4"), "--ass", P("cap.ass")])
    s, f = probe(P("v.mp4"), "stream=width,height,pix_fmt,color_transfer:format=duration")
    assert (s["width"], s["height"]) == (1080, 1920), s
    assert s["pix_fmt"] == "yuv420p" and s.get("color_transfer") == "bt709", s
    assert abs(float(f["duration"]) - 6) < 0.3, f
    lufs = ebur(P("v.mp4")); assert abs(lufs + 14) <= 1.0, f"loudness {lufs}"

@test("video/make_clip.py (batch CSV, fit-blur, 1:1)")
def _():
    open(P("clips.csv"), "w").write("name,start,end,focus,mode\nclipA,0,3,0.2,crop\nclipB,4,7,,fit-blur\n")
    sh([PY, S("video/make_clip.py"), P("landscape.mp4"), "--list", P("clips.csv"), "--outdir", P("batch"), "--aspect", "1:1"])
    for n in ("clipA", "clipB"):
        s, _ = probe(os.path.join(T, "batch", n + ".mp4"), "stream=width,height")
        assert (s["width"], s["height"]) == (1080, 1080), s

@test("video/burn_captions.py")
def _():
    sh([PY, S("video/captions.py"), P("talk.srt"), P("cap_land.ass"), "--res", "1920x1080", "--title", "TEST"])
    sh([PY, S("video/burn_captions.py"), P("landscape.mp4"), P("cap_land.ass"), P("burned.mp4")])
    s, _ = probe(P("burned.mp4"), "stream=width,height,codec_name,color_transfer")
    assert s["codec_name"] == "h264" and s["width"] == 1920 and s.get("color_transfer") == "bt709", s
    a, _ = probe(P("burned.mp4"), "stream=codec_name", "a:0"); assert a["codec_name"] == "aac"
    # pixels differ from source where the caption sits (bottom-centre, t=2s)
    def crop_md5(path):
        return sh(["ffmpeg", "-v", "error", "-ss", "2", "-i", path, "-frames:v", "1", "-vf", "crop=800:120:560:900",
                   "-f", "md5", "-"]).strip()
    assert crop_md5(P("burned.mp4")) != crop_md5(P("landscape.mp4")), "caption not visible"

@test("video/sdr_copy.py")
def _():
    sh([PY, S("video/sdr_copy.py"), P("hlg.mp4"), P("sdr.mp4")])
    s, _ = probe(P("sdr.mp4"), "stream=pix_fmt,color_transfer,color_primaries")
    assert s["pix_fmt"] == "yuv420p" and s["color_transfer"] == "bt709" and s["color_primaries"] == "bt709", s
    y = sh(["ffmpeg", "-v", "error", "-i", P("sdr.mp4"), "-vf", "signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-",
            "-frames:v", "1", "-f", "null", "-"])
    yavg = float(re.search(r"YAVG=([\d.]+)", y).group(1)); assert 30 < yavg < 220, f"YAVG {yavg}"
    out = sh([PY, S("video/sdr_copy.py"), P("landscape.mp4"), P("noop.mp4")])
    assert "already SDR" in out and not os.path.exists(P("noop.mp4"))

@test("video/name_file.py")
def _():
    os.makedirs(P("edits"))
    n1 = sh([PY, S("video/name_file.py"), "Sani", "pearl prank", "--date", "2026-12-04", "--dir", P("edits")]).strip()
    assert n1 == "Sani - pearl prank - 2026-12-04 v1.mp4", n1
    open(os.path.join(T, "edits", n1), "w").close()
    open(os.path.join(T, "edits", "Sani - pearl prank - 2026-12-04 v2 sdr.mp4"), "w").close()
    n3 = sh([PY, S("video/name_file.py"), "Sani", "pearl prank", "--date", "2026-12-04", "--dir", P("edits")]).strip()
    assert n3.endswith("v3.mp4"), n3
    bad = sh([PY, S("video/name_file.py"), "Jason/The:Ween", "gta 6?", "--date", "2026-12-04"]).strip()
    assert bad == "JasonTheWeen - gta 6 - 2026-12-04 v1.mp4", bad
    open(P("render.mov"), "w").close()
    dest = sh([PY, S("video/name_file.py"), "Sani", "pearl prank", "--date", "2026-12-04", "--dir", P("edits"), "--rename", P("render.mov")]).strip()
    assert dest.endswith("v3.mov") and os.path.exists(dest)

@test("podcast/loudnorm.py")
def _():
    out = json.loads(sh([PY, S("podcast/loudnorm.py"), P("episode.wav"), P("ep_audio.wav"), "--preset", "audio"]))
    assert out["pass"] and abs(out["after"]["integrated_lufs"] + 16) <= 1, out
    out = json.loads(sh([PY, S("podcast/loudnorm.py"), P("landscape.mp4"), P("ln.mp4"), "--preset", "video"]))
    assert out["pass"], out
    v, _ = probe(P("ln.mp4"), "stream=codec_name"); assert v["codec_name"] == "h264", "video not kept"

@test("podcast/media_report.py")
def _():
    r = json.loads(sh([PY, S("podcast/media_report.py"), P("episode.wav")]))
    assert any(abs(s["start"] - 4) < 0.3 and abs(s["dur"] - 2) < 0.3 for s in r["silences"]), r["silences"]
    r = json.loads(sh([PY, S("podcast/media_report.py"), P("scenes.mp4")]))
    assert len(r["scene_cuts"]) == 2 and abs(r["scene_cuts"][0] - 2) < 0.2, r

@test("ideas/add_idea.py")
def _():
    repo = P("repo")
    for d in ("marvel-channel", "misc"):
        os.makedirs(os.path.join(repo, d)); open(os.path.join(repo, d, "ideas.md"), "w").write(f"# {d}\n")
    assert sh([PY, S("ideas/add_idea.py"), repo, "--list"]).split() == ["marvel-channel", "misc"]
    sh([PY, S("ideas/add_idea.py"), repo, "marvel-channel", "Doomsday reaction", "Same-night breakdown.\n Two parts.", "--date", "2026-12-18"])
    sh([PY, S("ideas/add_idea.py"), repo, "marvel-channel", "Doomsday reaction", "dup", "--date", "2026-12-18"])
    t = open(os.path.join(repo, "marvel-channel", "ideas.md")).read()
    assert t.count("Doomsday") == 1 and "- 2026-12-18 — Doomsday reaction. Same-night breakdown. Two parts.\n" in t, t
    p = subprocess.run([PY, S("ideas/add_idea.py"), repo, "marvl", "x", "y"], capture_output=True, text=True)
    assert p.returncode != 0 and "unknown area" in p.stderr

@test("usage/chart.py")
def _():
    cpy = os.environ.get("CHART_PY") or (os.path.join(os.path.dirname(ROOT), "usage", "venv", "bin", "python"))
    if not os.path.exists(cpy): cpy = PY
    json.dump([["Bot A", 25], ["Bot B", 12], ["Bot C", 0.5]], open(P("u.json"), "w"))
    json.dump({"Group 1": ["Bot A", "Bot B"]}, open(P("g.json"), "w"))
    out = sh([cpy, S("usage/chart.py"), P("u.json"), P("u.png"), "Week test", "--groups", P("g.json"), "--csv", P("u.csv")])
    assert " 1  Bot A" in out and "<1%" in out
    assert open(P("u.png"), "rb").read(8) == b"\x89PNG\r\n\x1a\n" and os.path.getsize(P("u.png")) > 5000
    assert open(P("u.csv")).read().splitlines()[1] == "1,Bot A,25.0"

@test("money/bills_due.py")
def _():
    open(P("bills.csv"), "w").write("name,amount,due_day,frequency,last_amount\nPhone,55.00,7,monthly,50.00\n"
                                    "Streaming,12.99,20,monthly,\nInsurance,120.00,6,yearly:12,\nGym,15,0,weekly:fri,\n")
    p = subprocess.run([PY, S("money/bills_due.py"), P("bills.csv"), "--today", "2026-12-05", "--days", "3", "--balance", "100"],
                       capture_output=True, text=True)
    assert p.returncode == 1, p
    for s in ("Phone", "Insurance", "short by", "Price up: Phone"): assert s in p.stdout, p.stdout
    assert "Streaming" not in p.stdout.split("Price up")[0] and "Gym" not in p.stdout  # next Fri is Dec 11
    open(P("bills2.csv"), "w").write("name,amount,due_day,frequency\nStreaming,12.99,20,monthly\n")
    q = subprocess.run([PY, S("money/bills_due.py"), P("bills2.csv"), "--today", "2026-12-05"], capture_output=True, text=True)
    assert q.returncode == 0 and q.stdout == "", "should be silent"
    m = sh([PY, S("money/bills_due.py"), P("bills.csv"), "--today", "2026-12-05", "--month-summary"])
    assert "total $" in m and "Gym" in m and m.count("Gym") == 4, m

@test("money/spending_summary.py")
def _():
    open(P("tx.csv"), "w").write("date,description,amount,category\n2026-12-01,COFFEE SHOP #12,5.50,\n"
        "2026-12-02,Grocery Mart,82.10,\n2026-12-02,STREAMING CO,12.99,\n2026-12-03,Streaming Co,12.99,\n"
        "2026-12-04,Refund Grocery Mart,-10.00,\n2026-12-05,Gas Stop,40.00,Transport\n")
    open(P("budget.csv"), "w").write("category,monthly_budget\nFood,400\nEntertainment,20\nTransport,150\n")
    open(P("rules.csv"), "w").write("pattern,category\ncoffee,Food\ngrocery,Food\nstreaming,Entertainment\n")
    out = sh([PY, S("money/spending_summary.py"), P("tx.csv"), "--budget", P("budget.csv"), "--rules", P("rules.csv"),
              "--from", "2026-12-01", "--to", "2026-12-07"])
    assert re.search(r"Food\s+87\.60", out) and re.search(r"Entertainment\s+25\.98.*OVER", out), out
    assert "possible double charges" in out and "STREAMING CO 12.99" in out and "refunds/credits: 10.00" in out, out

@test("clipping/tracker.py")
def _():
    tr = P("tracker.csv"); open(tr, "w").write("clip,platform,link,campaign,views,estimated_payout,submitted\n")
    open(P("camps.csv"), "w").write("campaign,cpm,min_views,max_payout\nTestCamp,1.00,10000,50\n")
    sh([PY, S("clipping/tracker.py"), tr, "add", "clip01", "TikTok", "--campaign", "TestCamp", "--link", "https://example.com/1"])
    assert "already tracked" in sh([PY, S("clipping/tracker.py"), tr, "add", "clip01", "tiktok"])
    assert "est $0.00" in sh([PY, S("clipping/tracker.py"), tr, "views", "clip01", "TikTok", "9,000", "--campaigns", P("camps.csv")])
    assert "est $25.00" in sh([PY, S("clipping/tracker.py"), tr, "views", "clip01", "TikTok", "25000", "--campaigns", P("camps.csv")])
    assert "est $50.00" in sh([PY, S("clipping/tracker.py"), tr, "views", "clip01", "TikTok", "90000", "--campaigns", P("camps.csv")])
    s = sh([PY, S("clipping/tracker.py"), tr, "summary", "--campaigns", P("camps.csv")])
    assert "not yet submitted: clip01/TikTok" in s
    sh([PY, S("clipping/tracker.py"), tr, "submitted", "clip01", "TikTok", "--date", "2026-12-05"])
    assert "2026-12-05" in open(tr).read()

w = max(len(n) for n, _, _ in results)
for n, r, e in results:
    print(f"{r}  {n:<{w}}" + (f"\n      {e}" if e else ""))
fails = sum(r == "FAIL" for _, r, _ in results)
print(f"\n{len(results) - fails}/{len(results)} passed")
if "--keep" in sys.argv: print("samples kept in", T)
else: shutil.rmtree(T, ignore_errors=True)
sys.exit(1 if fails else 0)
