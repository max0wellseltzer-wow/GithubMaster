---
name: saccade-scan
description: Build a scanpath over a series by jumping to the points of largest change in order and dwelling a window there, reporting the jump order and dwell stats. Use this whenever Max wants to know where the eye should land first on a price or metric series. Pairs with changepoint, drawdown-stats and squint.
---

# saccade-scan

A SENSE lens of the point-of-view family (engine: pov-core). It copies how eyes read a chart: fast jumps (saccades) to the most salient points and short dwells there. Fixations are the largest absolute steps, picked greedily, with any step inside an earlier fixation's dwell window suppressed. For each fixation it gives the jump length, the dwell window's net move and its local volatility against the global level. The scanpath totals are the path length, the backward jumps, and the share of total movement captured against the share of bars covered.

## The tool (ships with this skill)

```
python saccade_scan.py --selftest
python saccade_scan.py <file|series> [--opt n=5 --opt dwell=2] [--json]
```
```python
from saccade_scan import apply
apply(closes, n=3, dwell=1)["stats"]["fixations"]   # bar numbers in visiting order
```
Example: `fixation 1: bar 8 (change -6.8) after a 8-bar saccade; dwell [6..10] net -3.8, local vol 1.9x global`

## Uses and limits

- Salience here is only step size. Volume, news and level crossings, which also draw a human eye, are not seen.
- With many fixations or a wide dwell on a short series the windows cover nearly everything, and the captured-vs-covered comparison stops meaning anything.
- Trading series: paper-only research.
