---
name: diauxie
description: Detect two-phase growth with a lag in between - a rise, then a plateau while something retools, then a second rise - distinguishing it from one uninterrupted climb. Use this whenever Max has a growth/adoption/throughput curve that may have stalled and resumed, wants to find a mid-growth plateau or a switch between two drivers, or asks "did this pause and then pick back up?". Pairs with changepoint and logistic-growth.
---

# diauxie

Give bacteria two sugars and they don't grow smoothly - they devour the easy one, then PAUSE while they retool their enzymes, then grow again on the hard one. The curve is rise-plateau-rise. Systems show the same signature: adoption that surges on one driver, stalls while something is rebuilt, then resumes on a new driver. Spotting the lag matters - it's the difference between "growth is over" and "growth paused and came back."

## The tool (ships with this skill)

`diauxie.py` - pure stdlib, deterministic, selftest 6/6:

```
from diauxie import detect
detect(series, flat_tol=0.05)
# -> {diauxic, pattern (per-step G/F/D), lag_span}
python diauxie.py --selftest   # a rise-plateau-rise curve reads GGGFFFGGG and is diauxic
```

- It labels each step grow/flat/drop relative to the series' span and looks for the `G+F+G+` signature - two growth phases separated by a lag plateau; `lag_span` locates the pause.

## Uses and its neighbors

Finding where a metric stalled and resumed (a growth curve that plateaued then re-accelerated on a new driver), distinguishing a true pause-and-resume from either a single climb or a permanent plateau. `diauxie` specifically wants the rise-pause-rise shape; `changepoint` finds a single level shift; `logistic-growth` models a climb that saturates and stays flat (no second rise). Tune `flat_tol` to how flat the lag must be to count.
