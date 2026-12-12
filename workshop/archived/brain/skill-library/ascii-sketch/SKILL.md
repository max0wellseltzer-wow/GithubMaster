---
name: ascii-sketch
description: Renders a series as an ASCII sparkline and a fixed-height ASCII line chart with min, max and last marked. Use this whenever Max wants to see a series's shape in the terminal without opening a chart. Pairs with sonify, small-multiples, cumulative-view and pov-core.
---

# ascii-sketch

A SENSE lens of the point-of-view family (engine: pov-core). Numbers in a column hide their shape; a picture shows it at once. This lens buckets a series to a terminal width and draws it twice in pure ASCII (safe on a cp1252 Windows console): an 8-level sparkline and a line chart with y labels, vertical connectors between columns, and the high '^', low 'v' and last 'o' marked. It also says where the last value sits in the range.

## The tool (ships with this skill)

```
python ascii_sketch.py --selftest
python ascii_sketch.py <series file> [--opt width=60] [--opt height=10] [--json]
```
```python
from ascii_sketch import apply
print(apply("close.csv", width=40)["stats"]["sparkline"])
```
Example: `sparkline [.::---==  ..:--=++***###]`

## Uses and limits

- Bucketing by mean hides spikes inside a bucket. Use a wider chart or fewer points to see them.
- The y axis is always min-max (never zero-based); stretch-axis shows how much that changes the impression.
- A sketch is for seeing shape only. It measures nothing.
