---
name: figure-eight
description: Alternates two views repeatedly (terms and sentences, or rows and columns) from a seed and records what each pass adds until nothing new appears. Use this whenever Max wants a theme or cluster traced to its closure instead of a single keyword hit. Pairs with gravity-cluster, union-find, saccade-scan and pov-core.
---

# figure-eight

A PLURAL lens of the point-of-view family (engine: pov-core). It loops between two views like a figure eight, and each loop feeds the other until a pass adds nothing. In text it alternates terms to sentences (every sentence holding a current term) with sentences to terms (every linking word, one found in 2+ sentences, inside those sentences), starting from a seed term. In items it alternates rows to columns (columns where a reached row is extreme, |z| >= 1) with columns to rows (rows extreme on a reached column), starting from the most extreme row. It records each pass's additions and lists what the closure never reached.

## The tool (ships with this skill)

```
python figure_eight.py --selftest
python figure_eight.py <file|text|plan|items.json> [--opt seed=cache --opt z=1.0] [--json]
```
```python
from figure_eight import apply
apply(notes, seed="cache")["stats"]   # seed, reached, total, linked, passes
```
Example: `[figure-eight] (text) from 'screener': closed after 4 pass(es), reaching 3 of 4 sentences via 2 terms`

## Uses and limits

- Linking is by exact content words, with no stems or synonyms, so "bar" and "bars" do not link. A text whose sentences share no word closes on the seed's own sentence.
- The items loop depends on the z threshold. A lower z reaches more.
- The default seed is the top keyword that links sentences. Pass `--opt seed` to follow a specific theme.
