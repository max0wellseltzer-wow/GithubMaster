---
name: hdr-view
description: Tone-map values with a robust Reinhard scale so small and large values both show detail, and list the items a linear scale crushed into one bin. Use this whenever Max looks at numbers where one huge value flattens the rest. Pairs with log-lens, unit-swap and order-of-magnitude.
---

# hdr-view

A DISTORT lens of the point-of-view family (engine: pov-core). On a linear scale one whale flattens everything else into a single shade. HDR photography fixes that with tone mapping, and this lens does the same to numbers. It maps the values into `bins` shades twice: once linearly (min-max), and once with the Reinhard operator z/(1+|z|) on the robust z (median / MAD), which is linear near the middle and saturates in the tails. It prints both shade strips, counts the shades each one uses, names the values the linear scale crushed together that HDR separates, and reports the dynamic range (max |x| / min nonzero |x|).

## The tool (ships with this skill)

```
python hdr_view.py --selftest
python hdr_view.py <series.csv|items.json> [--opt attr=turnover --opt bins=10] [--json]
```
```python
from hdr_view import apply, tone_map
v = apply([1, 2, 3, 4, 5, 6, 1000]); v["stats"]["linear_shades"], v["stats"]["hdr_shades"], v["stats"]["crushed"]
```
Example: `[hdr-view] (series) value: dynamic range 1e+03x; linear uses 2 shades, HDR 6; 6 value(s) recovered from the crush`

## Uses and limits

- HDR keeps order and gives up distance. Two tail values that are far apart can end up in neighbouring shades, so read magnitudes from the raw numbers.
- When MAD is 0 (more than half the values tie), the scale falls back to the standard deviation.
- The output is a view, not a transform for modelling. Sizing or signal use: paper-only.
