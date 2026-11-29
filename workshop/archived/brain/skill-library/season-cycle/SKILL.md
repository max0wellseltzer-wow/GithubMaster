---
name: season-cycle
description: Labels each bar of a series as growth, peak, decline or trough from its smoothed slope and level, and reports the current phase, phase durations and per-phase returns. Use this whenever Max looks at a chart and wants to know where in its cycle it sits now. Pairs with hmm-regimes, regime-split, phase-fold and pov-core.
---

# season-cycle

A TIME lens of the point-of-view family (engine: pov-core). The series is read as seasons. A zigzag on a short moving average finds the confirmed turning points: a reversal counts once the move from the last extreme passes a threshold. Bars near a turn are labelled peak or trough. Bars between a trough and a peak are growth, and bars between a peak and a trough are decline. The lens reports the current phase and how long it has run, the length of each phase, the mean log move per bar in each phase, and the number of completed cycles.

## The tool (ships with this skill)

```
python season_cycle.py --selftest
python season_cycle.py <series.csv|numbers> [--opt w=3 --opt pct=0.02 --opt band=1] [--json]
```
```python
from season_cycle import apply
v = apply(closes, pct=0.05); v["stats"]["phase"], v["stats"]["turns"], v["stats"]["cycles"]
```
The default threshold is max(1%, 3 x the median absolute bar change).

Example: `[season-cycle] (series) now in growth (bar 23, 12 bars in, unconfirmed); 2 turning points, 0 full cycles at 3.6% reversal`

## Uses and limits

- The current phase is never confirmed. A zigzag confirms a turn only after the move happens, so the last label lags by design.
- Labels come from the past only in the sense that each turn is confirmed later. A backtest that used these labels as signals would look ahead.
- The threshold sets the season length. Sweep `pct` before you trust a cycle count.
- Paper-only for trading series.
