---
name: headroom-task-finder-check
description: Checks from bench rows whether a task has headroom (bare right 3 to 7 of 10), so a preset can show a change. Use before judging a preset's quality, or when bare answers every task right. Reads only.
---

# Headroom task finder (check)

A task where bare is right every time proves nothing about quality: a piece that makes answers worse could not be
caught. A task has headroom when bare is right 3 to 7 times out of 10 (23-the-80-playbook.md, section "The task
with headroom"). This check reads the existing rows and says which sheets are in that band.

## Cost

No model is used. It reads `usage.txt`.

## Steps

1. Print bare's record per sheet and model (the table is from `model-router`):
   ```bash
   python3 -B {{GHM}}/loadout/skills/bench/model-router/model_route.py --arm bare
   ```
2. For each sheet and model, read `right` and `runs`. Count only sheets with 10 or more runs of bare.
3. A sheet is IN THE BAND when bare's right count is 3 to 7 of 10 (scale to the runs you have: 3 to 7 of 10 is 30 to 70 percent).
4. Check the sheet's grade is honest before using it: `memory-exam-keep` on that sheet must pass.
5. Report the sheets in the band. If none, run `headroom-task-finder-find` on a candidate sheet.

## Report

```
BAND:     <sheet> <model>: bare right <r> of <n> (<pct>%)
TOO EASY: <sheet>: bare right every run
TOO HARD: <sheet>: bare right 0 of <n>
GRADE:    <sheet>: keep check passes | not checked
```

## Rules

- Use only rows from one machine and one sheet label; other rows are another round.
- A task in the band is a place to test quality, not a place to test cost.

## When

Check, from existing bench rows, whether a task has headroom - bare answers right on 3 to 7 of 10 runs, so a preset that makes answers worse or better can show. Use before judging a preset's quality, or when every task so far is answered right by bare. Reads only.
