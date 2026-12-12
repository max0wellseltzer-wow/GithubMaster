---
name: mirror-image
description: Negates each claim in a text with grammar rules and flags the claims whose negation the text gives no evidence against, ranking absolute words where the negation is the safer bet. Use this whenever Max reads a confident note and wants to know which claims would read just as well flipped. Pairs with skeptic-eye, inflate, symmetry-variants and pov-core.
---

# mirror-image

A **mutate** lens that holds each claim up to a mirror. Every declarative sentence gets its negation by rule: intensifiers dropped, absolutes flipped (always to not always, never to sometimes), "not" added after the first auxiliary or removed, or else "It is not the case that ...". The original is then checked for evidence inside the text: a number, a source or a stated reason. Claims are ranked NEGATION SAFER (absolutes or intensifiers, which one counterexample refutes), FLIP-EQUAL (no evidence, or hedged) and ANCHORED.

## The tool (ships with this skill)

`mirror_image.py`: pure stdlib on top of pov-core. Selftest 6/6. `negate(sentence)` is exported.

```
python mirror_image.py <file|text> [--json]
python mirror_image.py --selftest
from mirror_image import apply, negate; negate("The job is green.")  # -> "The job is not green."
```

Example (pov-core probe text):

```
[mirror-image] (text) 7 claims mirrored: 2 absolutes where the negation is safer, 4 flip-equal, 1 anchored by evidence
  - NEGATION SAFER They say the crowd is always wrong!  ||  mirror: They say the crowd is not always wrong.
```

## Uses and limits

- Negation is rule-based and only touches the first auxiliary or absolute. Long sentences with several clauses may be negated in the wrong clause.
- "Evidence" means a marker is present, not that the evidence is good. A made-up number still counts as an anchor; use smell-test or numbers-pass for that.
- Questions and fragments under three words are skipped.
