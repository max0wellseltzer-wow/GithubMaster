---
name: map-generalize
description: Cartographic line generalisation (Douglas-Peucker) for price and equity curves - scale the curve to a unit box (optionally log prices), keep only the vertices farther than eps from the simplified line, and report the swing legs between them (bars and percent move); --profile counts vertices at eps 0.32 down to 0.005 and fits the complexity slope d log(count) / d log(1/eps) - 0 for a straight trend, about 1 for a random walk, near 0 again once a regular zig-zag's corners are all kept. Iterative, no recursion limit. Use this whenever Max wants the few swings that define a chart, asks "how many real legs did this move have?", "is this series smooth trend or noise at every scale?", wants swing points for a support or resistance study, or compares the roughness of two curves. Pairs with changepoint, drawdown-stats, hurst and texture-view.
---

# map-generalize

OUT THERE extra (cartography).

## The pitch [IMAGINED]

A coastline drawn at 1:10,000,000 keeps only the headlands that matter at that scale. Cartographers have an exact rule for which vertices survive. A chart is a coastline, and the vertices that survive generalisation are its real swings.

## The mechanism [REAL]

The Douglas-Peucker algorithm runs on (index/(n-1), scaled value), with an explicit stack instead of recursion and the distance constants hoisted per segment. It runs at a ladder of tolerances, and the log-log slope of vertex count against 1/eps is a scale-roughness measure. Selftest evidence:

- A straight trend keeps 2 vertices at every eps (slope 0).
- A V keeps its bottom, with legs -50% and +100%.
- A regular 400-bar zig-zag saturates at its 41 corners.
- A 1000-step random walk gives slope above 0.5 (it keeps adding detail at every scale).
- A 1500-bar convex curve, which would recurse about 1500 deep, runs fine.

The first version scanned segments with a function call per point. A 20,000-bar test took 108 s on this machine on 2026-10-16. Hoisting the constants brought the whole selftest under 1 s.

Closest live skills and why they differ: changepoint finds shifts in mean or variance, and drawdown-stats measures peak-to-trough. hurst and texture-view give roughness numbers. None returns the geometric swing vertices, and none gives a tolerance-ladder vertex count. metaphor.py: BUILD.

## Procedure

1. `python map_generalize.py prices.csv --col close --eps 0.02 --log` gives the swing legs.
2. `--profile` gives the complexity slope. Compare two instruments, or two periods of one instrument.
3. Swings are descriptive. Pre-register any rule built on them.

## Tool

```
python map_generalize.py SERIES.csv [--col close] [--eps 0.02] [--log] [--profile] [--json]
python map_generalize.py --selftest
```
Output (demo 1000-step random walk, `--eps 0.05 --log --profile`): `1001 bars -> 19 vertices at eps 0.05`, `bars 26 -> 86 (60 bars) +19.68%` ..., complexity slope `1.011`.

Selftest: 8 checks. **Planted 1, caught 1.** Multiplying the tolerance by 10 failed the zig-zag corner check.

## Limits

Unit-box scaling makes eps relative to the whole chart, so a longer history at the same eps gives coarser swings. Use `--log` for multi-year prices.

Pairs with changepoint, drawdown-stats, hurst and texture-view.

## Provenance

`skill-foundry dry run 2026-10-16: map-generalize: PASSES ALL GATES`. Finder top hit: isotonic-calibration, norm 0.13.
