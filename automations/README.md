# automations

These scripts and skill drafts replace jobs that Sanielle's bots were redoing by hand every time. The scripts handle the mechanical parts, like cutting, captions, loudness, file names, charts and CSV math, so the results come out the same each time and use less bot effort. The parts that need taste or judgment are written as skills in `skills/`.

Nothing here posts, sends, buys, or signs in to anything. Each script only reads and writes local files.

## Setup

- **Python 3.9+.** The scripts use only the standard library, except `usage/chart.py`, which needs matplotlib.
- **ffmpeg and ffprobe** with libx264, libx265, libass and zscale. The Debian `ffmpeg` package has all of these.
- **Fonts** for captions: TikTok Sans (OFL). The scripts look in `~/.fonts`, and fontconfig finds the fonts there too.
- **matplotlib** for the chart: `python3 -m venv venv && venv/bin/pip install matplotlib`
- Run every test with `python3 tests/run_tests.py`. See TESTING.md.

Every script prints its full help with `--help`.

## video/

| Script | What it does | Used by |
|---|---|---|
| `make_clip.py` | Cuts a section out of a long video and reframes it to 9:16 (or 16:9, 1:1, 4:5). It can crop, with `--focus` choosing which part of the frame to keep, or fit the whole picture over a blurred fill. It normalizes loudness to -14 LUFS and can burn in a captions file. A CSV list cuts many clips in one run. | Clip Cutter, SB Clip Maker, Sani TikTok, Archives Editor |
| `captions.py` | Turns an .srt file, or the word-timed .json from `sbpodcast/tools/transcribe.py`, into a styled .ass caption file in her house style: TikTok Sans SemiBold, white, near the bottom (above the TikTok and Reels buttons on vertical video), 2–4 words at a time, and a standalone "i" always changed to "I". An optional big bold title (TikTok Sans Black) shows at the top for the first few seconds. `--offset`/`--end` line the captions up with a clip cut from a longer video. | same |
| `burn_captions.py` | Burns an .ass file into any video and keeps the audio as it is. | same |
| `sdr_copy.py` | Makes a normal-screen (SDR, Rec.709) copy of an iPhone HDR video (HLG or PQ), so it doesn't look washed out or too bright on regular screens. It skips videos that are already SDR. | Sani TikTok, Archives Editor |
| `name_file.py` | Builds the house file name `Creator - description - YYYY-MM-DD vN.mp4`. The version number goes up automatically based on what's already in the folder. It strips characters that Drive doesn't allow, and `--rename` renames a file without ever overwriting another. | every editing bot (before saving to Drive) |

Example: three captioned vertical clips from a stream VOD

```
python3 video/captions.py vod.srt clip1.ass --offset 75 --end 112 --title "he did NOT see that coming"
python3 video/make_clip.py vod.mp4 1:15 1:52 out/clip1.mp4 --ass clip1.ass --focus 0.3
python3 video/name_file.py "JasonTheWeen" "gta 6 road rage" --dir out --rename out/clip1.mp4
```

If the source is iPhone HDR, run `sdr_copy.py` on it first.

## podcast/

| Script | What it does | Used by |
|---|---|---|
| `loudnorm.py` | Normalizes loudness in two passes and then checks the result. `--preset video` is -14 LUFS for YouTube, Reels and Shorts. `--preset audio` is -16 LUFS for Spotify and Apple. Both cap true peak at -1 dBTP. Any video stream is copied untouched. It prints the before and after loudness and a pass/fail, and exits with code 2 if it misses the target. | SB Episode Editor, SB Clip Maker |
| `media_report.py` | Reports on an episode or reference video: length, loudness, LRA and true peak, every pause (silence), and scene cuts with cuts per minute and average shot length. This is the same set of numbers used for the DOAC and Modern Wisdom style study. | SB Episode Editor |

## ideas/

| Script | What it does | Used by |
|---|---|---|
| `add_idea.py` | Adds `- YYYY-MM-DD — Title. The idea in a few lines.` to `<area>/ideas.md` in the sanielle-ideas repo. It refuses unknown areas unless you pass `--new-area`, so a typo doesn't create a new folder, and it skips duplicates. `--list` shows the areas. It doesn't commit; the bot commits afterwards. | Groki, Idea Lab |

## usage/

| Script | What it does | Used by |
|---|---|---|
| `chart.py` | Draws the weekly usage chart from `[["Bot", percent], ...]`. Bars are red for 20% and up, orange for 9% and up, and blue below that. An optional second panel shows usage by group. It also prints a ranked table and can write a CSV. | Groki (Wednesday usage report) |

## money/

All of these are read-only. They work on CSV exports and never connect to a bank. Keep real CSVs out of this repo.

| Script | What it does | Used by |
|---|---|---|
| `bills_due.py` | Lists bills due in the next N days, whether a given balance covers them, and any price increases. With `--month-summary` it lists the whole month and its total. It prints nothing and exits 0 when nothing is due, so the daily check stays quiet. It exits 1 when there's something to report. | Bill Watcher |
| `spending_summary.py` | Shows spending by category against a monthly budget, pro-rated to the date range. It categorizes transactions with simple keyword rules, flags categories over budget, and lists possible double charges (same merchant and amount within 3 days). | Money Tracker |

## clipping/

| Script | What it does | Used by |
|---|---|---|
| `tracker.py` | Keeps the clip tracker CSV (`clip,platform,link,campaign,views,estimated_payout,submitted`). Commands: add a post, update its views, which recalculates estimated pay from the campaign's CPM, minimum views and cap, mark it submitted, and print a summary by campaign, including what isn't submitted yet. It only edits the CSV and never posts or submits. | Clip Poster, Campaign Scout |

## skills/ (drafts)

These jobs need judgment, so they're written as skills instead of scripts. Each one is a SKILL.md with frontmatter.

| Skill | For |
|---|---|
| `nightly-bot-roundup` | Groki's 8 PM check for open questions and approvals. It stays silent when nothing is waiting. |
| `weekly-usage-report` | The Wednesday usage ranking and dashboard, using `usage/chart.py` |
| `clipping-campaign-vetting` | Campaign Scout's daily scan: checking the terms, working out the pay, and ranking campaigns |
| `podcast-clip-picking` | SB Clip Maker choosing 20–60s moments and writing hooks |
| `weekly-ai-digest` | AI Scout's Monday digest: primary sources only, no repeated items |
| `bot-group-matching-icons` | A matching icon set for each new group of bots |

These are already covered by her existing skills and aren't repeated here: ask-before-posting-or-deciding, save-videos-to-drive-by-creator, funny-tiktok-editing-standard.
