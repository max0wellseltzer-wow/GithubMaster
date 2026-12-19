# Recipe: find before you build

**Use it:** before you make ANY file, function, piece, stack or preset. Rule of the repo: nothing exists twice.
**Why:** sessions rebuilt things that already existed (Max, 2026-11-16: "If their is a way to stop claudes from
rebuilds it needs to be part of a githubmaster preset..."). The dupes guard refuses some copies on edit; the
gate (`dupes.clones`, `rebuild.island`) refuses the rest at commit. Finding first is cheaper than being refused.

## Steps

0. One screen of everything: `python -B workshop/build/lookGHM.py catalog`. One thing, with what uses it:
   `python -B workshop/build/lookGHM.py what <name>` (a piece, stack, preset, map or recipe).
1. Cards, cheapest first:
   `python -S -B loadout/kits/find/fractal/fractal.base/fractal.py find "<words>"`, then `fractal.py open "<id>"`.
2. The code graph: `graphify query "<words>" --budget 600`, `graphify explain <name>`, `graphify affected <name>`.
3. Every piece on one page: `workshop/maps/PIECES.md` (generated; first sentence of each piece's docstring).
4. Every stack and its proof: `workshop/bench/STACKS.md`. Every preset: `python -B loadout/presets/presetGHM.py list`.
5. Every saver past sessions measured: `workshop/vaults/wayfinder/first-whole-preset/23-every-saver-saved.md`.
6. Found something close? Extend it (a new variant `<thing>.<variant>` holds only what differs). Found nothing?
   `python -B workshop/build/makeGHM.py piece ...`.

## Real example

`settings_merge.py` is the one library every installer imports. A piece that writes `.claude/settings.json`
itself instead of calling `settings_merge.merge()` is a second copy, and gets refused.
