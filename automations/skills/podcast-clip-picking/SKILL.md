---
name: podcast-clip-picking
description: Use when choosing which moments of an SB Podcast episode (or any talk video) to cut into 20–60 second shorts. Covers picking and hooks; cutting is done with automations/video/make_clip.py.
---

# Picking podcast clips

1. Get a word-timestamped transcript first (sbpodcast/tools/transcribe.py) and read it in full. Don't pick from a skim.
2. Shortlist moments that make one complete thought in 20 to 60 seconds:
   - a story with a payoff
   - a strong or surprising opinion
   - a list the speaker actually said out loud
   - a clear, useful how-to
3. Each clip must make sense with no context. Start on the first strong sentence, not on "so" or "yeah", and end right after the payoff line.
4. Skip moments that only work with comment-bait ("comment X"), and moments where the speaker loses the point. Skip anything private about a guest unless it already aired in the full episode.
5. For each pick, write down the start and end times, a 1-line title hook in her own words (don't copy other creators' hook templates or catchphrases), and one line on why it should do well.
6. Write the picks to a clips.csv (name,start,end) and run make_clip.py in --list mode. Build captions with captions.py using the same start and end times.
7. Show her the list and the drafts. Publishing waits for her yes.
