---
name: texture-view
description: Measures roughness of a series per window as the ratio of second-difference to first-difference energy and labels windows smooth, grainy or rough. Use this whenever Max looks at a chart and wants to know where it is choppy versus smooth. Pairs with hurst, ewma-vol, envelope-view and pov-core.
---

# texture-view

A SENSE lens of the point-of-view family (engine: pov-core). Run a finger along a chart: some stretches glide, some are gritty, some saw back and forth. This lens measures that touch, per half-overlapping window, as mean|second difference| / mean|first difference|. A steady trend scores near 0, a random walk near 1.41 and a bar-by-bar zigzag near 2. It also reports the high-frequency share (1 minus the lag-1 autocorrelation of the moves) and the roughest and smoothest stretches.

## The tool (ships with this skill)

```
python texture_view.py --selftest
python texture_view.py <series file> [--opt window=8] [--json]
```
```python
from texture_view import apply
apply("close.csv")["stats"]["overall"]
```
Example: `bars 9-14: smooth (roughness 0.51, hf 0.23)`

## Uses and limits

- Roughness is scale-free, so a quiet choppy stretch and a violent choppy stretch score the same. Use envelope-view or ewma-vol for size.
- Short windows (the default is n/6, at least 6) are noisy. A label on one window is weak evidence.
- Paper-only: choppiness describes the past, it does not forecast it.
