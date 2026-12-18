---
name: evolve
kind: carry
does: Keep this run's shape, read every run's lessons, and at 3+ runs propose how the split should change.
in: goal
out:
cost: 1
---
Goal: {goal}. Last step: {last}.

1. `python -B {{GHM}}/loadout/kits/guide/flow/flow.split/flow_split.py --learn` keeps this run (each block's judge fails, seconds, effort) where every later run reads it.
2. `python -B {{GHM}}/loadout/kits/guide/flow/flow.split/flow_split.py --lessons`. TOO FEW runs: note it and stop here.
3. Three or more: name at most three changes to how asks are split (finer blocks where the judge sent work
   back, effort high where low blocks failed, a check that would have caught a fail sooner). Show them to the
   owner. With their yes, write them into <repo>/.claude/flow/blocks/split.md, a copy of the library's split
   block with the changes (the owner's block of the same name wins). If the repo has `deck`:
   `deck note flow.lessons "<the changes>"`.
The note you pass to `done`: the lessons' first line and the changes proposed (or none).
