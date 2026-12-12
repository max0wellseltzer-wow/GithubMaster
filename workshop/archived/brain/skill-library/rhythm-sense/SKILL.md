---
name: rhythm-sense
description: Measures sentence-length rhythm as a short-medium-long cadence string with its coefficient of variation, longest monotone run and alternation rate. Use this whenever Max rereads a note or prompt that feels flat or choppy. Pairs with texture-view, attention-tempo, plain-terms and pov-core.
---

# rhythm-sense

A SENSE lens of the point-of-view family (engine: pov-core). It hears a text as beats, ignoring what it says. Each sentence's word count becomes S, M or L against the median. The lens then measures the spread (CV), the longest flat stretch of similar-length sentences (within 25%) and how often the length direction flips. It gives a verdict: monotone, choppy or varied.

## The tool (ships with this skill)

```
python rhythm_sense.py --selftest
python rhythm_sense.py <file|text> [--json]
```
```python
from rhythm_sense import apply
v = apply(text); v["stats"]["cadence"], v["stats"]["verdict"], v["stats"]["run"]
```

Example: `[rhythm-sense] (plan) monotone: 6 beats, CV 0.20, flat run 6, alternation 0.67`

## Uses and limits

- Length is counted in words. A long sentence made of short clauses still reads as L.
- Sentence splitting is pov-core's heuristic. Bullet lists are read as plans, one beat per line.
- Needs 4 or more sentences. Series, items and code are refused.
