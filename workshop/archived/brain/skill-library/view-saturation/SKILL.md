---
name: view-saturation
description: Tracks the new findings each additional lens adds on a subject (new finding words and numbers per lens) and stops when the yield curve flattens, naming the saturation point. Use this whenever Max asks how many lenses are enough or whether to keep cycling views. Pairs with heaps-saturation, lens-carousel, epiphany-log and pov-core.
---

# view-saturation

A PLURAL lens of the point-of-view family (engine: pov-core). Each extra lens costs effort, so this lens measures whether the next one still pays. It runs lenses one by one: the ones you name, or a seeded shuffle of the family that keeps the first n able to read the subject. It turns each output into finding units (content words, plus numbers rounded to 3 significant digits) and counts the units no earlier lens produced. Saturation is the first lens after which novelty stays below `min_new` for `patience` lenses in a row. The Heaps exponent of the vocabulary curve says how far from flat it still is: near 1 means each lens still finds new things, near 0 means it has flattened.

## The tool (ships with this skill)

```
python view_saturation.py --selftest
python view_saturation.py <subject> [--opt lenses=a,b,c --opt n=15 --opt min_new=0.15 --opt patience=2 --opt seed=0] [--json]
```
```python
from view_saturation import apply, units
apply(closes, lenses="pinhole,prism,foreshortening,dutch-angle")["stats"]   # saturated_at, heaps, lenses_run, units
```
Example: `[view-saturation] (series) not saturated after 4 lenses; Heaps exponent 1.18 - keep cycling; 145 distinct units`

## Uses and limits

- New words are not new insights. A lens with a wide vocabulary scores high even when it repeats an idea, so pair this with epiphany-log, which counts changed conclusions.
- Results depend on lens order. Use a fixed seed and compare two seeds.
- A family run imports and executes up to n sibling lenses, about 1-3 s. Lenses that raise errors are skipped.
