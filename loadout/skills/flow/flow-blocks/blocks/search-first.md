---
name: search-first
kind: decide
does: Before building, find whether the thing (or half of it) exists already: build new, extend, or stop.
in: goal, FENCE.md
out: FOUND.md
exits: new, extend, exists
cost: 1
---
Goal: {goal}. The thing to build: the one named by `on=` in the step line, or the goal's.

Look, cheapest first, and keep each hit's path:
1. `graphify query "<its words>" --budget 600`, then `graphify def <likely names>`.
2. `python loadout/kits/find/fractal/fractal.base/fractal.py find "<its words>"` (folders, files, notes).
3. Already on its way? The `already-done` skill (base commits and open PRs on the same files), and claimGHM's list.
4. Sealed? The `do-not-reopen-lookup` skill. A sealed path needs the new object it names, or it stays shut.
Exit **exists** when a piece already does the job (or a sealed one forbids it): name it, how to use it, and stop.
Exit **extend** when a piece does part of it: the change goes there, not into a new file.
Exit **new** only when nothing does: name the nearest piece and why it is not the one.
Write {dir}/FOUND.md: each hit, its path, and the verdict line.
