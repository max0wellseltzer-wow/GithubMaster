---
name: model-router-read
description: Names the cheapest model with no wrong run for a task kind, from existing bench rows. Use when asked 'which model should do this', or before a model-router test. Reads only.
---

# Model router (read)

For each sheet and arm, the table lists every model that ran it, with runs, RIGHT and WRONG counts and the mean
cost. The route is the cheapest model with at least three runs and no WRONG run.

## Cost

None. It reads `usage.txt`.

## Steps

1. Run it on the task kind's sheet (a part of its name), optionally with one arm:
   ```bash
   python3 -B {{GHM}}/loadout/skills/bench/model-router/model_route.py --sheet <sheet part> --arm bare
   ```
2. Read each block: the sheet and arm, then one line per model, then the `ROUTE:` line.
3. A route of `none` means no model has three runs all RIGHT. Do not pick one; run `model-router-test`.
4. Use `--wrong 1` only to see a route that allows one wrong run. Say that you did.
5. The route is for this sheet only. A new task kind has no route until tested.
6. May Haiku be sent a task at all? `model_route.py --verified` lists each task kind Haiku sat under `x-apex`. Only
   VERIFIED kinds go to a Haiku helper; `--verified <arm> <model>` asks for another pair.

## Report

```
SHEET:    <sheet>, arm <arm>
MODELS:   <model>: runs <n>, right <r>, wrong <w>, mean $<x>
ROUTE:    <model> | none (<why>)
```

## Rules

- Same sheet label, same machine only. Rows from another round are not compared.
- A cheaper model with a WRONG run is not the route.

## When

Name the cheapest model that passed a task kind, from the bench's existing rows - per sheet and arm, each model's runs, right answers and mean cost, and the cheapest model with no wrong run. Use when choosing a model for a kind of task, or before a model-router test. Reads only.
