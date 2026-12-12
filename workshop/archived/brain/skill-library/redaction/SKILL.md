---
name: redaction
description: Blacks out every number in a text and counts the claims that collapse because the number was their predicate, against the claims that still stand. Use this whenever Max reads a numbers-heavy note and wants to know how much of its argument is the numbers. Pairs with numbers-pass, lens-flare, squash and pov-core.
---

# redaction

An **obliterate** lens that blacks out every number, along with its unit. A numeric claim COLLAPSES when the redacted block was its predicate (it follows is, was, of, at, about, maybe, than, = or :) or when fewer than three content words are left. Otherwise the number only DECORATES a claim that still stands. The share of all sentences that collapse measures how much the argument rests on numbers, and each of those numbers needs numbers-pass.

## The tool (ships with this skill)

`redaction.py`: pure stdlib on top of pov-core. Selftest 7/7.

```
python redaction.py <file|text> [--json]
python redaction.py --selftest
from redaction import apply; apply("Return was 12%.")   # 1 claim collapses
```

Example (pov-core probe text):

```
[redaction] (text) 2 of 2 numeric claims collapse without their numbers; 29% of all 7 sentences rest on a number
  - COLLAPSES (1 number): Costs are small, maybe ██.
```

## Uses and limits

- The predicate test is lexical. "We ran 40 tests and all passed" stands, while "the hit rate was 61%" collapses; an unusual phrasing can land on the wrong side.
- Dates and version numbers are redacted too, so a dated log reads as heavily number-dependent.
- It counts dependence; it does not check the numbers. Paper-only for trading notes.
