---
name: session-type-preset-away
description: Sets a repo up for away work (cloud session, ultra-cloud preset on a fresh clone). Use when the owner will not be at the PC, or says 'run this in the cloud' or 'away session'. Asks first.
---

# Session type preset (away)

For an away session the repo gets the preset **ultra-cloud**. Long work in a cloud session on a higher-tier model; the model is the owner's choice, not this skill's.
The preset's limits and steps are what the session follows. The owner decides; this skill shows the plan, then applies it after a yes.

## Steps

1. Read the repo's current preset, if it has one. Read the file `<repo>/.claude/preset.txt` (one name) or say there is none.
2. Show what the preset holds, read only:
   ```bash
   python -B {{GHM}}/loadout/presets/presetGHM.py show ultra-cloud
   ```
   Note the limits (the `env` lines) and the `BY HAND` steps.
3. Ask, in these words: "Set <repo> up as ultra-cloud for away sessions? It replaces the steps and limits of the current
   preset and keeps its pieces. Yes or no?" Wait for the answer.
4. Only after a yes:
   ```bash
   python -B {{GHM}}/loadout/presets/presetGHM.py apply ultra-cloud <folder> --local
   ```
   Always `--local` here, on a fresh clone of the repo. The preset's own note says why.
5. Report:
   ```
   SESSION TYPE: away -> ultra-cloud
   limits: <the env lines that were set>
   BY HAND: <the steps the owner does, or none>
   MISSING: <what this PC lacks, or none>
   ```

## Rules

- Never apply without a yes in this conversation.
- Apply to a fresh clone with `presetGHM.py apply ultra-cloud <folder> --local`, as the preset's own note says. The caveman plugin and the graph server are BY HAND or MISSING items: name each one. Do not pick the model; say which model the owner should set.

## When

Set a repo up for an away session - long work in a cloud session while the owner is away, using the ultra-cloud preset applied with --local to a fresh clone. Use when the owner will not be at the PC, or says "run this in the cloud" or "away session". Changes the repo settings only after a yes.
