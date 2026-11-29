---
name: watershed
description: Segment a series into basins separated by its valleys - each segment one hump between two local minima - a shape-based division of a signal into natural regions. Use this whenever Max wants to split a curve/signal/profile into regions at its valleys, group a series into peaks, segment by natural dividing points rather than a fixed window, or asks "where are the natural breaks between the humps?". Pairs with changepoint and caustics.
---

# watershed

Rain on a landscape runs downhill into basins separated by ridge lines; flood the terrain and those basins are its natural regions. The 1-D version splits a series at its VALLEYS - each resulting segment is one hump bounded by local minima. It's a shape-based segmentation: the dividers are where the signal dips lowest, not an arbitrary grid or a level shift.

## The tool (ships with this skill)

`watershed.py` - pure stdlib, deterministic, selftest 6/6:

```
from watershed import segments
segments(series)   # -> {segments: [(start,end), ...], valleys: [...], n_basins}
python watershed.py --selftest
```

- Splits at local minima (valley floors); the segments tile the series end to end, one basin per hump; a monotone series is a single basin.

## watershed vs changepoint

Different notions of "a break". `watershed` divides at VALLEYS - the low points between peaks (segment a multi-peaked signal into its humps, group a spectrum into bands, split activity into bursts separated by lulls). `changepoint` finds a shift in the MEAN LEVEL (a step up or down), and `caustics` finds where points pile up (density peaks). Reach for watershed when the meaningful dividers are the dips between rises.
