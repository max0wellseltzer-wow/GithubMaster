---
name: bee-brief
kind: check
does: Haiku bots read the repo together and hand over one card: files, the lines that matter, functions that do it already, notes.
in: goal
run: python -B {{GHM}}/loadout/kits/hive/bee/bee.base/hive.py brief "{goal}"
cost: 0
---
The runner does this one: a card of about fifteen lines. Open only what it names; go on searching only if none of it fits.
