---
name: first-person-rewrite
description: Rewrite passive and unowned claims of a text into first person and count the claims nobody owns. Use this whenever Max wants to see who actually did or decided each thing in a report or post-mortem. Pairs with source-labels, promise-ledger and over-the-shoulder.
---

# first-person-rewrite

A PERSONA lens of the point-of-view family (engine: pov-core). Passive voice and impersonal sources ('it was decided', 'they say', 'somehow') hide who acted. Each passive sentence is rewritten in the active voice. When a 'by X' names the actor, X becomes the subject ('The nightly job rebuilt the cache.'). When nothing does, `[WHO?]` (or a given `who`) is put in front, so the missing owner is visible ('[WHO?] raised the limit.'). The count of unowned claims is the headline.

## The tool (ships with this skill)

```
python first_person_rewrite.py --selftest
python first_person_rewrite.py <file|text> [--opt who=I] [--json]
```
```python
from first_person_rewrite import apply
v = apply(postmortem); v["stats"]["unowned"], [f["what"] for f in v["findings"]]
```
Example: `[unowned] The limit was raised.  =>  [WHO?] raised the limit.`

## Uses and limits

- Passive detection is a regex (be-verb + participle-like ending). Adjectives such as 'is broken' or 'was red' can be read as passive, and irregular participles outside the ending list are missed.
- The rewrite keeps the original word order of the remainder. It is a pointer to the missing owner, not polished prose.
