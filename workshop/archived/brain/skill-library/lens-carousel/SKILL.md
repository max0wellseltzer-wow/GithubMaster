---
name: lens-carousel
description: Runs a fixed cycle of K sibling lenses on one subject and diffs their outputs pairwise, reporting each lens's unique findings and the most redundant pair. Use this whenever Max wants several points of view on one note, plan or series side by side. Pairs with vantage-rotation, small-multiples, random-lens and pov-core.
---

# lens-carousel

A PLURAL lens of the point-of-view family (engine: pov-core). It turns one subject through K sibling lenses and diffs what they said. For each lens it reports the share of its findings that no other lens in the cycle produced, and it gives the overlap of every pair. That shows which points of view add something and which repeat each other on this subject.

## The tool (ships with this skill)

```
python lens_carousel.py --selftest
python lens_carousel.py <subject> [--opt k=4 | --opt lenses=spotlight,squint] [--json]
```
```python
from lens_carousel import apply
v = apply(text, k=4); v["stats"]["cycle"], v["stats"]["unique"], v["stats"]["most_redundant"]
```
The family is discovered the way pov-core's ratify does it. The cycle is fixed: K start points are spread evenly over the sorted family, and from each one the next lens that can read the subject's kind is taken. Meta lenses (this one, random-lens) are never in a cycle.

Example: `[lens-carousel] (text) carousel of 4 lenses on one text: most redundant pair erase-the-center ~ second-person-mirror (0.06); most original meaning-drift`

## Uses and limits

- Overlap is token-trigram Jaccard on what the lenses said. Two lenses can agree in meaning with different words.
- Runs K sibling tools in-process. A sibling that raises is skipped. Cost is K lens runs.
- The cycle changes as the family grows. Pass `lenses=` for a repeatable comparison.
