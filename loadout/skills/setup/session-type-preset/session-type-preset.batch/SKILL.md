---
name: session-type-preset-batch
description: Sets a repo up with lean-short for unattended jobs like bench runs. Use when a job runs unattended, or on "batch this" or "set up for a long unattended job". Asks first.
---

# Session type preset (batch)

For a batch session the repo gets the preset **lean-short**. Work nobody pauses, so the 5-minute prompt cache is the right trade.
The preset's limits and steps are what the session follows. The owner decides; this skill shows the plan, then applies it after a yes.

## Steps

1. Read the repo's current preset, if it has one. Read the file `<repo>/.claude/preset.txt` (one name) or say there is none.
2. Show what the preset holds, read only:
   ```bash
   python -B {{GHM}}/loadout/presets/presetGHM.py show lean-short
   ```
   Note the limits (the `env` lines) and the `BY HAND` steps.
3. Ask, in these words: "Set <repo> up as lean-short for batch sessions? It replaces the steps and limits of the current
   preset and keeps its pieces. Yes or no?" Wait for the answer.
4. Only after a yes:
   ```bash
   python -B {{GHM}}/loadout/presets/presetGHM.py apply lean-short <repo>
   ```
   Add `--local` only if the owner wants the change kept out of git.
5. Report:
   ```
   SESSION TYPE: batch -> lean-short
   limits: <the env lines that were set>
   BY HAND: <the steps the owner does, or none>
   MISSING: <what this PC lacks, or none>
   ```

## Rules

- Never apply without a yes in this conversation.
- The 5-minute cache is lost after a pause over 5 minutes, so use this only when nobody is expected to reply. If a person may reply, use deep instead.

## When

Set a repo up for a batch session - long jobs nobody pauses, such as a bench run or scheduled tasks, using the lean-short preset with its 5-minute cache. Use when a job will run unattended, or someone says "batch this" or "set up for a long unattended job". Changes the repo settings only after a yes.
