---
name: pinhole
description: Look through many tiny seeded random windows of a subject (series slices or sentence samples) and measure how stable the impression is across peeks. Use this whenever Max wants to know whether a quick partial look would give the same verdict as the whole. Pairs with bootstrap-ci, aperture-sweep and spotlight.
---

# pinhole

A SENSE lens of the point-of-view family (engine: pov-core). Most quick looks are pinhole looks: a few bars of a chart, one paragraph of a memo. This lens takes many seeded random peeks and measures how often a single peek gives the same verdict as the whole. For a series, the verdict is the sign of the net move, and it also reports the spread and extremes of the peek moves. For a text, a peek is one sentence, the verdict is whether it shows the main theme word, and it reports which top-3 keyword each peek sees first.

## The tool (ships with this skill)

```
python pinhole.py --selftest
python pinhole.py <file|series|text> [--opt peeks=40 --opt width=0.125 --opt seed=0] [--json]
```
```python
from pinhole import apply
apply(closes, peeks=100)["stats"]["stability"]   # share of peeks that agree with the whole
```
Example: `[pinhole] (series) pinhole stability 82% over 40 peeks of 3/24 bars`

## Uses and limits

- Peeks are random with replacement, and the seed is fixed (`pinhole/<seed>`), so runs repeat exactly.
- Stability measures only agreement with the whole's verdict. If the whole is itself noise, high agreement means nothing.
- The text verdict is keyword-based. Trading series: paper-only research.
