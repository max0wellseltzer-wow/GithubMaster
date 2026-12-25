---
name: bee-seek
kind: check
does: A Haiku bot reads the whole repo's index and names the files the goal is about, so the session opens only those.
in: goal
run: python -B {{GHM}}/loadout/kits/hive/bee/bee.base/hive.py seek "{goal}"
cost: 0
---
The runner does this one: up to five files, best first, each with its own first line. Open the first; go on only if it is not it.
