---
name: weekly-usage-report
description: Use for the weekly bot-usage report, or when the user asks which bots use the most. Ranks the bots, draws the chart with automations/usage/chart.py, updates the dashboard and suggests a few cuts.
---

# Weekly usage report

1. Pull this week's usage per bot and routine from the usage tool, along with the total share of the weekly limit and the reset time.
2. Write the data as [["Bot", percent], ...] and the groups (Clipping, SB Podcast, Personal brand, Money, Helpers) as JSON. Then run `chart.py data.json out.png "Week of …" --groups groups.json --csv out.csv`.
3. Update the dashboard page with the new numbers, keeping the layout the same.
4. Suggest at most 3 cuts, aimed at the biggest users first. Give each one its tradeoff in a few words (for example, batch edits in one request, run scans less often, or skip duplicate checks between bots). Don't change any bot or routine without her yes.
5. Send a short summary: the top 3 bots with their percentages, how much of the limit is used, when it resets, and the dashboard link. Send it once a week, before the reset.
