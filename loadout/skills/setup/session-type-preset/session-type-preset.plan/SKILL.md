---
name: session-type-preset-plan
description: "Sets a repo up for planning: reading widely without editing (deep-read preset). Use when someone plans or surveys across many files before changes, or says 'plan this session'. Asks first."
---

# Session type preset (plan)

For a plan session the repo gets the preset **deep-read**. Breadth first over the cards, depth by a helper, and no edits: the preset is for answering, not changing.
The preset's limits and steps are what the session follows. The owner decides; this skill shows the plan, then applies it after a yes.

## Steps

1. Read the repo's current preset, if it has one. Read the file `<repo>/.claude/preset.txt` (one name) or say there is none.
2. Show what the preset holds, read only:
   ```bash
   python -B {{GHM}}/loadout/presets/presetGHM.py show deep-read
   ```
   Note the limits (the `env` lines) and the `BY HAND` steps.
3. Ask, in these words: "Set <repo> up as deep-read for plan sessions? It replaces the steps and limits of the current
   preset and keeps its pieces. Yes or no?" Wait for the answer.
4. Only after a yes:
   ```bash
   python -B {{GHM}}/loadout/presets/presetGHM.py apply deep-read <repo>
   ```
   Add `--local` only if the owner wants the change kept out of git.
5. Report:
   ```
   SESSION TYPE: plan -> deep-read
   limits: <the env lines that were set>
   BY HAND: <the steps the owner does, or none>
   MISSING: <what this PC lacks, or none>
   ```

## Rules

- Never apply without a yes in this conversation.
- A planning session ends in a written plan, not in edits. If the owner starts to edit, say the preset is a read preset and ask whether to switch to deep.

## When

Set a repo up for a planning session - reading a large body of notes or code without editing it, breadth first, with the preset deep-read. Use when someone plans, surveys or asks questions across many files before any change, or says "plan this session". Changes the repo settings only after a yes.
