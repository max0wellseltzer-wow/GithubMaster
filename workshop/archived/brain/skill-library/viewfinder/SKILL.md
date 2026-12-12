---
name: viewfinder
description: State the frame of an analysis, what its filters, date ranges and limits keep inside and what was cropped out before it began, from a text or a table. Use this whenever Max reads a result and asks what was left out of the frame. Pairs with survivorship-view, edge-of-map and blind-spot-sweep.
---

# viewfinder

A VANTAGE lens of the point-of-view family (engine: pov-core). Every result was framed before anyone looked at it. For a text, the lens pulls the clauses that set five frame edges: time, universe, threshold, source and sample. It also pulls the explicit crop clauses (excluding, without, dropped, delisted), and names each edge that no clause states. For a table, the frame is the row count, the numeric ranges and the text levels. The crops are gaps in an evenly stepped index, constant columns, single-level text columns, and values piled on a hard floor or ceiling (clipped or censored).

## The tool (ships with this skill)

```
python viewfinder.py --selftest
python viewfinder.py <note.md|table.csv> [--json]
```
```python
from viewfinder import apply
v = apply(open("RESULT.md").read()); v["stats"]["unstated"], v["stats"]["crops"]
v = apply(rows, kind="table"); v["stats"]["crops"]      # e.g. ['day gap 4->8', 'fee constant']
```
Example: `[viewfinder] (text) frame: 2 of 5 edges stated, 0 explicit crop(s), unstated: universe, threshold, sample`

## Uses and limits

- Text mode uses heuristic regexes. A stated edge means a matching clause exists, not that the frame is correct, and phrasing the patterns do not know is missed.
- An UNSTATED edge is a question to ask, not proof that something is missing.
- In table mode it can only see crops that leave a trace in the table. Rows dropped before the table was built, such as delisted symbols, are invisible here; pair it with survivorship-view.
- Backtest frames: paper-only.
