---
name: session-type-preset-review
description: Sets a repo up for review with every guard and gate on (ship-guarded). Use when reviewing a change before it lands, or on 'review session' or 'make sure this lands clean'. Asks first.
---

# Session type preset (review)

For a review session the repo gets the preset **ship-guarded**. Every guard and the gate run, and cards find the place and the duplicates.
The preset's limits and steps are what the session follows. The owner decides; this skill shows the plan, then applies it after a yes.

## Steps

1. Read the repo's current preset, if it has one. Read the file `<repo>/.claude/preset.txt` (one name) or say there is none.
2. Show what the preset holds, read only:
   ```bash
   python -B {{GHM}}/loadout/presets/presetGHM.py show ship-guarded
   ```
   Note the limits (the `env` lines) and the `BY HAND` steps.
3. Ask, in these words: "Set <repo> up as ship-guarded for review sessions? It replaces the steps and limits of the current
   preset and keeps its pieces. Yes or no?" Wait for the answer.
4. Only after a yes:
   ```bash
   python -B {{GHM}}/loadout/presets/presetGHM.py apply ship-guarded <repo>
   ```
   Add `--local` only if the owner wants the change kept out of git.
5. Report:
   ```
   SESSION TYPE: review -> ship-guarded
   limits: <the env lines that were set>
   BY HAND: <the steps the owner does, or none>
   MISSING: <what this PC lacks, or none>
   ```

## Rules

- Never apply without a yes in this conversation.
- A change does not count as done until the gate passes. Show the gate result in the report.

## When

Set a repo up for a review session - checking or changing code that must land clean, with every guard and the gate on, using the ship-guarded preset. Use when someone reviews a change before it lands, or says "review session" or "make sure this lands clean". Changes the repo settings only after a yes.
