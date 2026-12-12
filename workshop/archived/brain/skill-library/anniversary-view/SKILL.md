---
name: anniversary-view
description: Compares the same calendar point across prior cycles - the value at the same phase of each earlier cycle and its change over the following window - and ranks the current cycle against them. Use this whenever Max asks how this month, quarter or season compares to the same point in earlier years. Pairs with pov-core, seasonality-test, phase-fold and rank-stats.
---

# anniversary-view

A **time** lens that looks sideways through the calendar. It stands at one point of the cycle (default the last bar) and looks back exactly 1, 2, 3... periods to the same point in every earlier cycle. For each anniversary it reads the level, the change over the `window` bars leading in, and the change over the `window` bars that followed. It then ranks this cycle's lead-in among them and says what followed this calendar point before, with the count of cycles always shown.

## The tool (ships with this skill)

`anniversary_view.py` - pure stdlib on pov-core, selftest 7/7. Reads `series`.

```
python anniversary_view.py monthly.csv --opt period=12 --opt window=3
python anniversary_view.py daily.csv --opt period=5 --opt at=120
python anniversary_view.py --selftest
```
Example: `THIS cycle (bar 23, phase 2 of 7): lead-in -0.4 ranks 2 of 4 anniversaries; after this point the series rose in 2/3 earlier cycles (mean +0.9)`

## Uses and limits

- Use it for "same week last year" questions on prices, volumes, runtimes or sign-ups.
- The period is given, not detected. phase-fold finds it, and the default is 12, 7 or 4 depending on length.
- A handful of cycles is a thin sample. "Rose in 3/3" is not evidence of a seasonal edge, and seasonality-test does the test.
- Paper-only.
