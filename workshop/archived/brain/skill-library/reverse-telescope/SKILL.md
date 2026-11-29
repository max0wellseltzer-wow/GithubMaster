---
name: reverse-telescope
description: Shrinks a big worry by sizing one focus item against several wholes it belongs to (share of total, rank, sd units, share of range and path length, share of sentences). Use this whenever Max is alarmed by one loss, one bug or one bad row. Pairs with prism, order-of-magnitude, per-capita and pov-core.
---

# reverse-telescope

A SCALE lens of the point-of-view family (engine: pov-core). Looking through the wrong end of a telescope makes a looming thing small, but only if it really is small. The lens picks the worry: `--opt focus`, else the most extreme row, the worst single step of a series, or the sentence with the most alarm words. It then sizes the worry against several wholes at once. For a row: share of gross, rank, sd units, ratio to the median, and the mean without it. For a series step: share of the range and of the path length, step-sd, and how often a step that bad has already happened. For a sentence: share of sentences and of words. A worry over 20% of its whole is reported as genuinely large.

## The tool (ships with this skill)

```
python reverse_telescope.py --selftest
python reverse_telescope.py <items.json|table.csv|series|text> [--opt focus=NAME --opt col=pnl] [--json]
```
```python
from reverse_telescope import apply
apply(trades, focus="2026-10-14", col="pnl")["stats"]   # focus, share
```
Example: `[reverse-telescope] (series) through the wrong end: 'step 8' is 22% of its whole - genuinely large`

## Uses and limits

- The lens sizes the worry. It does not dismiss it: a worry that is large in every whole stays large.
- Alarm words come from a small fixed list, and text with none is refused.
- Trading losses are paper-only research.
