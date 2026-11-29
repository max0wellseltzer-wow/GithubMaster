---
name: peripheral-vision
description: List what sits at the edges of a text (one-off mentions, parentheticals, last lines, footnotes, trailing etc) that a center-first read skips. Use this whenever Max wants the easily missed side remarks of a doc, memo or reply pulled into view. Pairs with blind-spot-sweep, read-as-human and spotlight.
---

# peripheral-vision

An AROUND lens of the point-of-view family (engine: pov-core). A center-first read takes in the main claims and skips the rim. This lens reads only the rim: parenthetical asides, note/PS/footnote lines, sentences that trail off with 'etc' or 'and so on', 'also' and 'by the way' asides, the last line, and capitalized names mentioned exactly once. Exceptions and caveats tend to hide there.

## The tool (ships with this skill)

```
python peripheral_vision.py --selftest
python peripheral_vision.py <file|text> [--json]
```
```python
from peripheral_vision import apply
[f["what"] for f in apply("memo.md")["findings"] if f["edge"] == "parenthetical"]
```
Example: `parenthetical: (except on Fridays when the VPN is down)`

## Uses and limits

- One-off names are capitalized words that appear once and do not open their sentence. Ordinary words capitalized for emphasis also show up.
- Markdown bullets starting with `*` count as note lines, which is noisy on bullet-heavy files.
- It only lists the edges. Whether one matters is for doubt-mind or a human to judge.
