---
name: model-router-test
description: Sits a task kind's sheet on each candidate model, five runs each, to find the cheapest always-right one. Use when model-router-read finds no route or a new task kind needs one. Costs the most of any bench skill; asks first.
---

# Model router (test)

Runs the same frozen sheet under bare on each candidate model, five runs each, then reads the route from the rows.

## Cost (say this, then ask)

- The cost depends on the model. Bare on the wide-four task costs $0.42-0.47 a run on sonnet, and $0.06-0.12 a run on
  haiku on the wide-resume task (23-the-80-playbook.md). Opus costs more than sonnet: check the rows before a big run.
- Estimate: models x 5 runs x cost per run. Show the total before you ask.
- Ask: "Run bare 5 times on each of <models> for <sheet>? About $<total>." Wait for yes.

## Steps

1. Run `memory-exam-keep` on the sheet. A sheet that is not kept gives no route.
2. For each candidate model, run bare five times (each call appends rows; repeat until five per model):
   ```bash
   python3 -B {{GHM}}/workshop/bench/benchGHM.py --exam <repo> --questions <sheet.toml> --model <model> --arm bare
   ```
3. Read the route:
   ```bash
   python3 -B {{GHM}}/loadout/skills/bench/model-router/model_route.py --sheet <sheet part> --arm bare
   ```
4. If the cheapest right-every-time model is not clearly cheaper than the next one, say the difference is within noise.
5. Use the route as a lead for the next task kind, not a rule for all of them.

## Report

```
SHEET:    <sheet>, <n> runs per model
MODELS:   <model>: right <r>/<n>, mean $<x>
ROUTE:    <model> | none
NOISE:    <yes | no> (<why>)
```

## Rules

- Five runs a side is the least that can name a route. Three can not separate models reliably.
- Never route a kind of task to a model that was WRONG on it in any run.

## When

Sit a task kind's sheet under bare on each candidate model, five runs each, to find the cheapest model that is right every time. Use when model-router-read finds no route, or when a new task kind needs one. Starts real sessions; costs the most of any bench skill; asks first.
