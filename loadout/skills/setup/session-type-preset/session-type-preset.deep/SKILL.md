---
name: session-type-preset-deep
description: Sets a repo up for long, context-heavy work with a person present (lean-long). Use when starting a long build or hard task, or on 'deep session' or 'set this up for long work'. Asks first.
---

# Session type preset (deep)

For a deep session the repo gets the preset **lean-long**. Long work where time is cheap and usage is not; a pause is cheap because /clear resumes from a packet.
The preset's limits and steps are what the session follows. The owner decides; this skill shows the plan, then applies it after a yes.

## Steps

1. Read the repo's current preset, if it has one. Read the file `<repo>/.claude/preset.txt` (one name) or say there is none.
2. Show what the preset holds, read only:
   ```bash
   python -B {{GHM}}/loadout/presets/presetGHM.py show lean-long
   ```
   Note the limits (the `env` lines) and the `BY HAND` steps.
3. Ask, in these words: "Set <repo> up as lean-long for deep sessions? It replaces the steps and limits of the current
   preset and keeps its pieces. Yes or no?" Wait for the answer.
4. Only after a yes:
   ```bash
   python -B {{GHM}}/loadout/presets/presetGHM.py apply lean-long <repo>
   ```
   Add `--local` only if the owner wants the change kept out of git.
5. Report:
   ```
   SESSION TYPE: deep -> lean-long
   limits: <the env lines that were set>
   BY HAND: <the steps the owner does, or none>
   MISSING: <what this PC lacks, or none>
   ```

## Rules

- Never apply without a yes in this conversation.
- A person is present, so the session may pause. Use /clear with the packet rather than a new conversation for a break. The owner may run a handoff by hand (BY HAND line).

## When

Set a repo up for a deep work session - long, context-heavy work with a person present, using the lean-long preset. Use when someone starts a long build or a hard task and says "deep session" or "set this up for long work". Changes the repo settings only after a yes.
