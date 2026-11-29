---
name: lens-flare
description: Scores each sentence of a text for glare from superlatives, outsized numbers and exclamations and reports the one dazzling element, its share of all glare and the caveat sentences it washes out. Use this whenever Max reads a pitch or result note and wants to see what the headline number is hiding. Pairs with spotlight, peacock-tail, skeptic-eye and pov-core.
---

# lens-flare

A **sense** lens that models how a reader's eye gets dazzled. Each sentence gets glare points:
- 1.5 for each superlative or absolute;
- 1 for each exclamation mark;
- 2.5 for each number next to a performance word (Sharpe, return, profit, growth) or carrying a % or x unit, and 1 for any other number. Dates and years score nothing.

The FLARE is the brightest element and its sentence's share of all glare. The caveat sentences (maybe, but, revises, fails, cost, risk, only) are listed as the ones the flare washes out, usually with glare close to zero.

## The tool (ships with this skill)

`lens_flare.py`: pure stdlib on top of pov-core. Selftest 6/6.

```
python lens_flare.py <file|text> [--json]
python lens_flare.py --selftest
from lens_flare import apply; apply("Revenue grew 900%! Margins fell slightly.")
```

Example (pov-core probe text):

```
[lens-flare] (text) '3.4' flares with 67% of the glare and washes out 4 caveat sentence(s)
  - washed out (glare 0.0, caveat 'revises'): The data came from TradingView, which revises recent bars.
```

## Uses and limits

- The glare weights are fixed heuristics, and the -est superlative rule has a stop list (test, latest, interest ...) that will miss some words.
- It finds what dazzles. It does not judge whether the flare is false; use smell-test for too-good-to-be-true checks.
- Paper-only when reading trading results.
