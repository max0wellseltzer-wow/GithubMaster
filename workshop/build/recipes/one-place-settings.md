# Recipe: everything in one place (the preset file)

**Use it:** a way of working depends on settings, limits, plugins or steps by hand.
**Why:** Max, 2026-11-23: "I want all things/variables like settings to live in one place for ease of access and
improved organization. That one place is githubmaster." And: "We need the instructions on how to activate any
token saving measure that does not automatically get saved between sessions."

## Steps

1. Every lever goes into the preset's json: `pieces`, `env` (limits), `settings`, `judged` (why a lever without
   a bench row is in), `outside` (plugins `plugin:<name>` and steps `hand:<what>`, each with a `how`).
2. `python -B loadout/presets/presetGHM.py show <preset>` checks this PC: `ok`, `MISSING` (with how), `BY HAND`.
3. Never leave a lever only in a user's own settings or in a handoff.

## Real example

`workshop/vaults/wayfinder/first-whole-preset/REPEAT.md` and `loadout/presets/use/lean-long.json`.
