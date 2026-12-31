---
name: bee-twin
kind: check
does: A Haiku bot looks through every documented function for one that already does the goal, whatever it is called.
in: goal
run: python -B {{GHM}}/loadout/kits/hive/bee/bee.base/hive.py twin "{goal}"
cost: 0
---
The runner does this one: up to five functions with their line numbers. Read each named one before writing anything new.
