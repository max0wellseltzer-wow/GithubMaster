---
name: pareidolia-check
description: Counts pattern detections such as streaks, double tops and breakouts on a series and on seeded shuffles of it and reports the false-face rate of each detector. Use this whenever Max sees a chart pattern and wants to know how often shuffled noise shows the same face. Pairs with signal-nulls, noise-pick-force, null-calibration-certificate and pov-core.
---

# pareidolia-check

A SUBCONSCIOUS lens of the point-of-view family (engine: pov-core). People see faces in clouds and double tops in noise. This lens runs four face detectors (streak, double-top, breakout, v-reversal) on the real series and on seeded permutations of its own moves (same moves, order destroyed). For each detector it reports the real count, the shuffle mean, p (share of shuffles with as many faces) and the false-face rate (share of shuffles showing one at all). p > 0.2 marks a FACE IN THE CLOUDS.

## The tool (ships with this skill)

```
python pareidolia_check.py --selftest
python pareidolia_check.py <series file> [--opt shuffles=200] [--json]
```
```python
from pareidolia_check import apply
[(f["detector"], f["p"]) for f in apply("close.csv")["findings"]]
```
Example: `double-top: real 1 vs shuffled mean 0.54; p 0.41; noise shows one 42% of the time - FACE IN THE CLOUDS (noise draws it)`

## Uses and limits

- Paper-only. A low p says the pattern is unusual for shuffled moves of this series, not that it predicts anything.
- Shuffling keeps the move distribution but kills volatility clustering, so clustered-vol series can look "unusual" for that reason alone.
- Four fixed detectors with fixed thresholds. Running many detectors and picking the one with low p is itself a multiple-testing trap (see fdr-control).
- The seed comes from the series, so the same input always gives the same answer.
