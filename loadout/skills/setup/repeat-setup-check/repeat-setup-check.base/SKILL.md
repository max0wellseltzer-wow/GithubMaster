---
name: repeat-setup-check
description: "Checks a repo matches a preset: each item ok, MISSING, DIFFERS or BY HAND. Use after a fresh clone, or asked 'is this set up like lean-long' or 'what is missing from my setup'. Reads only."
---

# Repeat setup check

A preset is one file that holds a whole way of working: its pieces, limits, settings and steps. A handoff does
not carry the settings, so a new clone may lack them. This check says what is in place and what is not.

## Steps

1. Get the repo folder and the preset name (for example `lean-long`). If the owner is not sure of the name, list
   them:
   ```bash
   python -B {{GHM}}/loadout/presets/presetGHM.py list
   ```
2. Run the check:
   ```bash
   python -B {{GHM}}/loadout/skills/setup/repeat-setup-check/repeat_check.py <repo> <preset>
   ```
3. Read each line. The label says what it is:
   - `ok`: in place.
   - `MISSING`: not in place. Apply the preset to fix it (see below).
   - `DIFFERS`: a limit has another value. It may be the owner's own choice; say so.
   - `PC`: a plugin the PC lacks, with the command the line gives.
   - `BY HAND`: a step no file can hold. The owner does it each time.
   - `PIECE`: a piece the doctor finds missing or changed.
4. Report in this shape:
   ```
   REPEAT <preset> in <repo>: <n> of <m> lines fine
   MISSING: <list, or none>
   DIFFERS: <list, or none>
   PC: <list, or none>
   BY HAND: <list, or none>
   fix: presetGHM.py apply <preset> <repo>  (ask first; it changes the repo's settings)
   ```

## Rules

- Read only. This check never writes the repo or the settings. To fix a MISSING line, the owner says yes to
  `presetGHM.py apply <preset> <repo>`, which is a different step.
- A `DIFFERS` limit that the owner set by hand is kept by apply. Say so, and do not call it wrong.
- Run it on a fresh clone to see what a clone lacks. A clone's settings.local.json is never in git.

## When

Check whether a repo or a clone is set up the way a named preset says - each limit, setting, plugin, BY HAND step and piece, marked ok, MISSING, DIFFERS or BY HAND. Use after a fresh clone, before repeating a working setup in another folder, or when someone asks "is this repo set up like lean-long" or "what is missing from my setup". Reads only and changes nothing.
