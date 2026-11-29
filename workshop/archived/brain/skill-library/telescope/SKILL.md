---
name: telescope
description: Reduce a long text or series to its top few coarse features seen from far away (theme words, section gist, net drift, range and segment means). Use this whenever Max wants the 10-second far view of a long document or long series. Pairs with zoom-ladder, squint and microscope.
---

# telescope

A SCALE lens of the point-of-view family (engine: pov-core). It steps back until the detail is gone. A text becomes its five theme words plus one line per section (markdown headings, else paragraphs, else equal sentence chunks) with each section's share of the words and its two-word gist. A series becomes its net drift, where its range sits, and a few segment means with an up/down path such as `v^^`.

## The tool (ships with this skill)

```
python telescope.py --selftest
python telescope.py <file|text|series> [--opt parts=4] [--json]
```
```python
from telescope import apply
apply("C:/Users/Max/.claude/skills/pov-core/SKILL.md")["findings"]
```
Example: `[telescope] (series) from far away: v^^ across 4 segments, net +9.8`

## Uses and limits

- Gists are word frequencies, not summaries. A section full of stop words gets a thin gist.
- Segment means hide everything inside a segment. Use zoom-ladder to see what a coarser view erases.
- Plans are read as text with one blob per step. For trading series it is paper-only research.
