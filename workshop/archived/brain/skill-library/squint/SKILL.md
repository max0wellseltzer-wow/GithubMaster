---
name: squint
description: Blur a series heavily with a wide moving average and classify its big shape as up, down, U, cap or flat. Use this whenever Max wants the one-word shape of a series before any detail. Pairs with telescope, regime-split and saccade-scan.
---

# squint

A DISTORT lens of the point-of-view family (engine: pov-core). Squinting at a chart blurs away the wiggles and leaves the silhouette. The series gets a centred moving average a quarter of its length wide. The thirds of the blurred curve are compared against a tolerance of 0.25 standard deviations: flat when all thirds are within it, U when the middle sags, cap when it bulges, otherwise up or down. It also says how much detail the blur erased and whether the shape survives at half and double the tolerance.

## The tool (ships with this skill)

```
python squint.py --selftest
python squint.py <file|series> [--opt width=0.25] [--json]
```
```python
from squint import apply
apply([float((i - 20) ** 2) for i in range(41)])["stats"]["shape"]   # 'U'
```
Example: `[squint] (series) squinting, the series is 'up'`

## Uses and limits

- Five shapes only. An S-curve or a double dip reads as up/down or U.
- The tolerance scales with the series' own spread, so a tiny but steady drift in a noisy series reads as flat. That is the point of squinting.
- Trading series: paper-only research.
