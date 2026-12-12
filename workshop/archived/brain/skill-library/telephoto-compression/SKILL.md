---
name: telephoto-compression
description: Shows how distance in time compresses differences between far items by binning a series in geometric age bins from now and measuring the variation each far bin hides. Use this whenever Max compares the recent stretch with the deep past as if the past were flat. Pairs with foreshortening, zoom-ladder, powers-of-ten and pov-core.
---

# telephoto-compression

A SCALE lens of the point-of-view family (engine: pov-core). A telephoto lens squeezes far objects together until a whole mountain range looks like one flat wall, and memory and long charts do the same to the deep past. The lens cuts a series into geometric age bins counted back from now (sizes 1, 2, 4, 8, ...) and shows each far bin as a single blob, its mean. It reports the range each bin hides and the step it shows to the nearer bin. It then decomposes the variance: the share lost inside geometric bins against an even-time view with the same number of bins, and how much of the loss sits in the far half.

## The tool (ships with this skill)

```
python telephoto_compression.py --selftest
python telephoto_compression.py <series> [--opt base=2] [--json]
```
```python
from telephoto_compression import apply, geometric_bins
apply(closes)["stats"]   # bins, lost_geometric, lost_even, far_share
```
Example: `[telephoto-compression] (series) 5 geometric bins hide 33% of the variation (even-time bins: 28%); 100% of what is hidden lies in the far half`

## Uses and limits

- Series only, with 8+ points. The oldest bin holds whatever is left over, so it can be shorter or longer than the geometric size.
- The lens measures what a log-time view hides. It does not decide whether the near or the far past matters more.
- Trading series are paper-only research.
