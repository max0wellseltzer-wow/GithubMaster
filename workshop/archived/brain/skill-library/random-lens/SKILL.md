---
name: random-lens
description: Draws view lenses from the family at random with a seed, runs them on one subject and keeps the most surprising finding of each. Use this whenever Max is stuck on a subject and wants a serendipitous new point of view. Pairs with lens-carousel, vantage-rotation, levy-flight and pov-core.
---

# random-lens

A PLURAL lens of the point-of-view family (engine: pov-core). A seeded draw picks lenses from the family. Each drawn lens runs on the subject, and from its output the lens keeps only the finding that is least present in the subject itself: the most word trigrams the subject does not already contain. The same seed always draws the same lenses, so a lucky find can be repeated.

## The tool (ships with this skill)

```
python random_lens.py --selftest
python random_lens.py <subject> [--opt seed=7 --opt n=2] [--json]
```
```python
from random_lens import apply
v = apply(text, seed=7, n=3); v["stats"]["drawn"], [f["what"] for f in v["findings"]]
```
A lens that cannot read the subject's kind is skipped and the next draw is taken. Meta lenses (this one, lens-carousel) are never drawn.

Example: `[random-lens] (text) seed 0 drew opponent-lawyer, rack-focus from 132 lenses; most surprising finding novelty 1.00`

## Uses and limits

- "Surprising" means lexically new against the subject, not true or useful. Check the finding with the lens that made it.
- The draw depends on the family roster. A new sibling changes which lenses a seed picks.
- Runs sibling tools in-process. A sibling that raises is skipped.
