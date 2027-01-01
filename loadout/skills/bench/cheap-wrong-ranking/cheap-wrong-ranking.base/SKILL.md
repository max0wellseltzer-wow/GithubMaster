---
name: cheap-wrong-ranking
description: Ranks bench arms by cost, counting only all-RIGHT arms, so a cheap wrong arm shows as a loss. Use when choosing the cheapest arm, or when a ranking shows a cheap arm that answers wrong. Read only.
---

# Cheap wrong ranking

Ranks arms by their mean cost. An arm counts as a winner only if every one of its runs was RIGHT. A cheap run
that was WRONG is a loss, not a saving. The bench's `vs bare` figure compares means on the same sheet and model.

## Cost

No model is used. It reads `usage.txt`.

## Steps

1. Rank every sheet, newest first:
   ```bash
   python3 -B {{GHM}}/workshop/bench/armsGHM.py
   ```
2. Or one sheet (a part of its name is enough):
   ```bash
   python3 -B {{GHM}}/workshop/bench/armsGHM.py <sheet part>
   ```
   Add `--md` for a markdown table to paste in a page.
3. Read the winners: the cheapest arm whose runs were all RIGHT, with its `vs bare` figure.
4. Read the losses: any arm cheaper than bare that has a WRONG run. Report them as losses.
5. Check the run counts in the table. A winner on one or two runs is a lead: confirm with `receipt-rule-judge`.

## Report

```
SHEET:    <sheet>, model <model>
WINNER:   <arm>: $<mean>, <vs bare>%, all <n> RIGHT
LOSSES:   <arm>: cheaper but <k> WRONG
RUNS:     <n> per arm: enough | lead only
```

## Rules

- Never call a cheap-but-wrong arm a saving.
- Cost is shown beside the verdict, never instead of it.

## When

Rank bench arms by cost from usage.txt, counting only arms where every run was RIGHT, so a cheap but wrong arm is shown as a loss and never a saving. Use when choosing the cheapest arm for a task, or when a ranking shows a cheap arm that gets questions wrong. Reads only.
