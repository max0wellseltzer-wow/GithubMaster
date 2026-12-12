---
name: usage-report-week
description: Show a repo's usage one row per week instead of per session, with the same columns and scoreboard, to see whether the repo's sessions cost more or less over time. Use when asked for a weekly usage view, a trend in spend, or a comparison of weeks.
---

# Usage report (week)

The same reader as `usage-report-sessions`, grouped by week. Reads transcripts only; writes nothing.

## Steps

1. Run it for the repo:
   ```bash
   python3 -B {{GHM}}/loadout/usageGHM.py <repo> --week
   ```
2. Read one row per week. Compare the cache write share, the helper tokens and the hook output between weeks.
3. Note a week that is incomplete (the current one). Say it is partial.
4. Report the trend in plain words, with the two numbers that changed most.

## Report

```
WEEKS:    <n> weeks for <repo> (the last one partial: yes | no)
trend:    <measure>: <week> <value> -> <week> <value>
largest:  <week> <value of the biggest measure>
```

## Rules

- A week with one or two sessions is not a trend. Say how many sessions each week has.
- Report only what the table shows. Do not set targets.
