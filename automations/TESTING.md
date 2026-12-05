# Testing

Run all tests (about 15 seconds):

```
python3 automations/tests/run_tests.py          # add --keep to keep the sample files
CHART_PY=/path/to/venv/bin/python python3 automations/tests/run_tests.py   # python that has matplotlib
```

The test script makes its own small sample media in a temporary folder and deletes it at the end. No media is committed. The samples are:

- `landscape.mp4`: a 12 s 1920x1080 30 fps `testsrc2` pattern with a quiet 440 Hz tone
- `episode.wav`: tone at -26 dB, 2 s of silence, then tone at -20 dB (a stand-in for a podcast with a pause)
- `scenes.mp4`: red, blue and green for 2 s each (2 known scene cuts)
- `hlg.mp4`: a 2 s 10-bit HEVC clip tagged BT.2020 / HLG, like an iPhone HDR video
- `talk.srt`: 3 captions, using lowercase "i", "i'm" and "i'll"

## What each test checks

| Script | Checks | Result (2026-12-05 15:51 MST) |
|---|---|---|
| video/captions.py | The SemiBold and Title styles are present, there are no lowercase standalone "i", `I'm`/`I'll` are fixed, PlayRes is 1080x1920, `--offset/--end` keeps only the captions inside the window, and the word-timed JSON input works at 1920x1080 | PASS |
| video/make_clip.py (single) | 2 to 8 s cut with captions gives 1080x1920, yuv420p, bt709, a 6.0 s ±0.3 duration, and loudness within ±1 LU of -14 LUFS | PASS |
| video/make_clip.py (batch) | A CSV with 2 clips (crop with focus 0.2, and fit-blur) at 1:1 gives two 1080x1080 files | PASS |
| video/burn_captions.py | Output is H.264 at 1920 wide with bt709 and AAC audio kept, and the caption area's pixels differ from the source | PASS |
| video/sdr_copy.py | HLG in gives yuv420p bt709/bt709 out with average luma between 30 and 220; an SDR input is skipped with "already SDR" | PASS |
| video/name_file.py | Gives `Sani - pearl prank - 2026-12-04 v1.mp4`, bumps to v3 when v1 and "v2 sdr" exist, strips illegal characters, and `--rename` moves the file | PASS |
| podcast/loudnorm.py | Audio preset lands within ±1 LU of -16 LUFS, and video preset passes with the video stream kept as h264 | PASS |
| podcast/media_report.py | Finds the 2 s silence at 4 s, and finds exactly 2 scene cuts, the first at about 2 s | PASS |
| ideas/add_idea.py | `--list` shows the areas, an entry has the exact `- 2026-12-18 — Title. Text` format with newlines collapsed, a duplicate is skipped, and an unknown area is refused | PASS |
| usage/chart.py | Ranked table and "<1%" printed, a valid PNG over 5 KB, and correct CSV rows (run with matplotlib 3.11.2 in a venv) | PASS |
| money/bills_due.py | Bills due within 3 days are listed, "short by" shows when the balance is too low, a price increase is flagged and the exit code is 1; with nothing due it prints nothing and exits 0; the month summary counts a weekly bill 4 times in December 2026 | PASS |
| money/spending_summary.py | Keyword rules sort Food to 87.60, Entertainment is 25.98 and over budget, a double streaming charge is flagged, and the refund is counted | PASS |
| clipping/tracker.py | Adding a post, blocking a duplicate add, and pay estimates of $0 under the minimum views, $25 at 25K views at $1 CPM, and $50 at the cap; summary lists unsubmitted posts; marking a post submitted works | PASS |

**13/13 passed.** Environment: Debian, Python 3.13.5, ffmpeg 7.1.5, TikTok Sans fonts in `~/.fonts`. Every script's `--help` also runs without errors.

I also looked at frames by eye. The vertical clip shows the bold title near the top and SemiBold captions in the lower part of the frame, clear of the app's buttons. The landscape burn-in shows the captions near the bottom. Both use TikTok Sans.
