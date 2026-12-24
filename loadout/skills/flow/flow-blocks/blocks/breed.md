---
name: breed
kind: do
does: Make the next contender from measured parts: the soup's champion, a cross of the two best, or the last winner with the one gene that lost a panel fixed.
in: last
out: loadout/presets/experiments/crown/<name>.json
cost: 2
---
Read before choosing: `python3 -B {{GHM}}/workshop/bench/soupGHM.py genes` (what each piece is worth, with its band)
and `crownGHM.py status` (where each arm stands, panel by panel).
Pick ONE of: `soupGHM.py soup --write` (bred champion), `soupGHM.py cross A B` (a child is kept only if it beats both
parents), or a hand-made child that changes one thing from the last contender, aimed at the panel that beat it.
One change at a time, so a verdict can say which change paid. Write it as loadout/presets/experiments/crown/<name>.json
with a `for` that names its parent and the one change. Prove it applies: `presetGHM.py apply <name> <tmp> --local`.
Record the soup's guess before any run: `soupGHM.py predict <name> --record`.
