---
name: dendro
description: Read a history of fat and lean periods from a per-period magnitude series - label each period against the series' own baseline, find the fattest and leanest, and detect the longest sustained drought (a run of lean periods). Use this whenever Max has an activity/output/throughput series over time (commits per week, revenue per month, users per day) and wants to find productive vs stalled stretches, spot a prolonged slump, or do "version/commit archaeology". Pairs with erosion and changepoint.
---

# dendro

A tree writes its life in rings: wide for good years, narrow for lean, and a run of narrow rings is a drought recorded in wood you can read decades later. Any per-period magnitude series is a set of rings - commits per week, revenue per month, active users per day - and reading them tells you the history: which periods were abundant, which were starved, and whether there was a sustained drought rather than a one-off dip.

## The tool (ships with this skill)

`dendro.py` - pure stdlib, deterministic, selftest 6/6:

```
from dendro import read_rings
r = read_rings(widths)
# r = {labels (fat/normal/lean), fattest, leanest, longest_drought, drought_start, good_years, mean}
python dendro.py --selftest
```

- Each period is labeled relative to the series mean/sd, so "lean" means lean *for this series*, not an absolute cutoff.
- `longest_drought` + `drought_start` pinpoint the worst sustained slump; `good_years` lists the abundant periods.

## Uses

Finding the stalled stretches in a project's commit history, the slump quarters in a revenue series, the quiet weeks in an activity log - and distinguishing a genuine drought (a run of lean periods) from isolated bad weeks. `dendro` reads the texture of a history; `erosion` answers whether there's an overall monotone decline/rise beneath it, and `changepoint` finds a single level shift - run them together to tell "a rough patch" from "a lasting regime change."
