---
name: phase-fold
description: Folds a series on a period and overlays all cycles to build the average cycle shape with its per-phase spread, peak and trough phase and the variance the fold explains, scanning periods when none is given. Use this whenever Max suspects a weekly, monthly or session rhythm in a series. Pairs with pov-core, fft-spectrum, seasonality-test and anniversary-view.
---

# phase-fold

A **time / scale** lens that stacks every cycle on top of the others. After removing the straight-line trend, the series is folded at period P. The mean and spread at each phase form the average cycle shape, the peak and trough phases say when in the cycle things happen, and R-squared says how much of the detrended variance the shape explains. With no period given it scans 2..max_period for the best F statistic. Because a scan always finds a best period, it pays the selection cost: the same scan on 30 seeded shuffles gives a scan p-value. Without that p-value it would be a bare optimizer.

## The tool (ships with this skill)

`phase_fold.py` - pure stdlib on pov-core, selftest 7/7. Reads `series`.

```
python phase_fold.py hourly.csv --opt period=24
python phase_fold.py daily.csv --opt max_period=30
python phase_fold.py --selftest
```
Example (planted period-7 sine): `FOLD period 7 (scanned 2..20, scan p=0.032): 20.0 cycles, R^2 0.90, F 188.95; shape amplitude 4.084 vs residual sd 0.4901`

## Uses and limits

- Use it to look for day-of-week, month-end or session-hour shapes before a seasonality test.
- Detrending is linear only, so a curved trend can show up as a fake long period.
- The scan p-value covers the scan, not your earlier choices of series and window.
- Paper-only: a cycle shape in history is a hypothesis.
