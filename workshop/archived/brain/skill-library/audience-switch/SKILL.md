---
name: audience-switch
description: Rewrites one text for a novice, an executive and an engineer by keeping or dropping each sentence on audience scores and listing the terms each audience needs defined, then reports what changes between the three. Use this whenever Max writes something that more than one kind of reader will see. Pairs with plain-terms, beginners-eye, expert-eye and pov-core.
---

# audience-switch

A PERSONA lens of the point-of-view family (engine: pov-core). It cuts one text three ways and diffs the cuts:
- the novice keeps sentences with at most one jargon term and gets those terms listed to define first;
- the executive keeps the top 3 sentences that carry decision, cost or risk weight;
- the engineer keeps sentences with a mechanism (if, because, from, data, numbers, file names) and drops the vague ones.

The result is the core every audience keeps, what only one audience gets and what every audience drops.

## The tool (ships with this skill)

```
python audience_switch.py --selftest
python audience_switch.py <file|text> [--json]
```
```python
from audience_switch import apply, jargon
v = apply(note); v["stats"]["cuts"], v["stats"]["core"], v["stats"]["define"]
```

Example: `[audience-switch] (text) three cuts of 7 sentences: core [4, 5] kept for all, 0 dropped by all, 2 terms a novice needs defined`

## Uses and limits

- It selects sentences. It does not rephrase them. Jargon is acronyms, code-style names, words with digits and a short term list.
- A sentence every audience drops is a candidate for deletion, not proof it is useless.
- Reads text and plans with 3 or more sentences.
