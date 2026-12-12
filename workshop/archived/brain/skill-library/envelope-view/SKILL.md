---
name: envelope-view
description: Measures the oscillation amplitude envelope of a series around a moving-average trend and reports where the swing widens or narrows. Use this whenever Max looks at a chart and wants to know if its swings are growing or shrinking. Pairs with texture-view, garch-vol, ewma-vol and pov-core.
---

# envelope-view

A SCALE lens of the point-of-view family (engine: pov-core). Strip out the trend and what is left is the swing; its outline is the envelope. This lens takes a centered moving-average trend, measures half the trailing range of the residual at every bar, and reports whether that amplitude is WIDENING, NARROWING or steady (late half vs early half), where it widened and narrowed fastest, the widest band, and the current amplitude against its median and as a percent of the trend level.

## The tool (ships with this skill)

```
python envelope_view.py --selftest
python envelope_view.py <series file> [--opt window=8] [--json]
```
```python
from envelope_view import apply
apply("close.csv")["stats"]["shape"]
```
Example: `envelope NARROWING: late-half amplitude 0.9086 vs early 1.686 (x0.54), slope -0.02872/bar`

## Uses and limits

- The centered trend uses future bars, so the envelope is descriptive only; it must never feed a signal (look-ahead). Paper-only.
- One crash dominates the trailing range for `window` bars, so a single shock reads as a wide stretch.
- The default window is n/8 (at least 4). Pass a window that matches the cycle you care about.
