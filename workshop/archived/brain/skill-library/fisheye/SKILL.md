---
name: fisheye
description: Views a series through a fisheye that magnifies recent bars and compresses old ones on a log-age scale, and reports the recent share of the view, the fisheye mean and slope against the flat ones. Use this whenever Max judges a long chart and wants to know how much of his impression comes from the last few bars. Pairs with ewma-vol, telescope, cumulative-view and pov-core.
---

# fisheye

A **distort** lens on time. Memory and most dashboards act like a fisheye: the last few bars fill the view and years of history shrink to a sliver. This lens makes that distortion explicit. Each bar of age a gets width log(a+2) - log(a+1), so half the view is always the newest sqrt(n+1)-1 bars. It then compares what the fisheye sees with what the flat record says.

## The tool (ships with this skill)

`fisheye.py`: pure stdlib on top of pov-core. Selftest 7/7.

```
python fisheye.py <series.csv|numbers> [--json]      # numbers: one per line, or space-/comma-separated (file or CLI args)
python fisheye.py --selftest
from fisheye import apply; apply([100.0, 101.2, ...])
```

Example (pov-core probe series):

```
[fisheye] (series) newest 4 of 24 bars fill half the view; slope keeps its sign; mean shifts +0.76 sd
  - fisheye mean 106.6 vs flat mean 103.8 (+0.76 sd): the view reads higher than the whole record
```

The findings give the share of the view held by the newest 20% of bars, the fisheye and flat means, the fisheye-weighted and flat least-squares slopes (with a SIGN FLIPS flag), and a resample at ages 0, 1, 3, 7, 15 ...

## Uses and limits

- It measures how much a recent-heavy view differs from the record. It does not say which view is right; a regime change can make the fisheye the better guide.
- The log-age weighting is fixed. For a tunable decay use ewma-vol or telescope.
- Paper-only when applied to prices.
