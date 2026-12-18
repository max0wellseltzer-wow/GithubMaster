---
name: promote
kind: carry
does: Turn a kept winner into the new default for new sessions, with Max's yes first; record why and how to undo.
in: last
out: PROMOTE.md
cost: 2
---
Never switch the default without Max: ask once, with the paired numbers (solved, cost, n) for the winner against the
current default. On yes: make the winner a preset in loadout/presets/use/ (start layers become pieces or a preset
file), point `DEFAULT` in loadout/presets/everywhereGHM.py at it, add its row to README "Which preset for which
situation", and write {dir}/PROMOTE.md: what changed, the evidence rows, and the one command that undoes it.
On no: write why to PROMOTE.md and stop.
