---
name: usage-window-now
description: Shows how much of the five-hour usage window is spent and when it resets. Use when a heavy task might hit the limit, on "when does usage reset", or before a big task late in a window.
---

# Usage window (now)

A subscription's usage counts in five-hour windows that start with the first request after the last one ended.
Claude Code shows no window, so this works it out from the transcripts on this PC. It reads only.

## Steps

1. Run it:
   ```bash
   python3 -S -B {{GHM}}/loadout/kits/limit/budget/budget.window/usage_window.py now
   ```
2. Read the line for now: the spend in the window (weighted by list price), and the time it resets. Read the rows
   for the last week's windows, for the largest one to compare against.
3. Compare: if the window is near the week's largest, a heavy task now may run into the limit halfway. Say so.
4. Report the reset time in the owner's local time.

## Report

```
WINDOW:  <spent> spent now, resets at <time>
week:    largest window <spent> at <time>; this window is <percent> of it
advice:  <start the task now | wait until <time> | no concern>
```

## Rules

- The spend is an estimate from transcripts, weighted by list price. Say "about".
- Only this PC's sessions are counted. Say so when the owner works on other PCs.

## When

Show how much of the current five-hour usage window this PC has spent and when it resets, with last week's windows, from the transcripts on this PC. Use when a heavy task might hit the usage limit, when asked when usage resets, or before a big task near the end of a window.
