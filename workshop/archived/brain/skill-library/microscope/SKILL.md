---
name: microscope
description: Expand the single densest sentence of a text (or the most extreme bar of a series) into its sub-claims, numbers, qualifiers and causal links. Use this whenever Max wants one loaded sentence or one outlier bar taken apart piece by piece. Pairs with numbers-pass, smuggled-premise and telescope.
---

# microscope

A FOCUS lens of the point-of-view family (engine: pov-core). It ignores everything except the one spot that packs the most, then magnifies it: in a text, the sentence with the most numbers, causal links and qualifiers per word; in a series, the bar with the largest move against the series' own moves. That one spot is split into its parts so each can be checked alone.

## The tool (ships with this skill)

```
python microscope.py --selftest
python microscope.py <file|text> [--kind text|series] [--json]
```
```python
from microscope import apply
v = apply("path/to/memo.md")            # or a list of floats
v["stats"]["sentence"], v["findings"]   # each finding: clause / number / qualifier / causal
```
Example: `[microscope] (series) most extreme bar is #8 of 24 (move -6.8, z -3.88)` with the before/after bars and how much of the move reverted within 3 bars.

## Uses and limits

- Density is a heuristic score (2 x numbers + 2 x causal words + 1.5 x qualifiers + content words / 4). Long sentences with many plain words can win by length.
- The clause splitter cuts on commas, semicolons and because/and/but/which/if/so. It is not a grammar parser.
- Series mode looks only at one bar. Pair it with telescope for the far view. For trading series it is paper-only research.
