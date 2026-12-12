---
name: apprentice-master
description: Splits a text or plan into what a master would skip (sentences whose content is already covered earlier) and what an apprentice would need (definite references never introduced, undefined acronyms, unitless numbers). Use this whenever Max writes a handoff or how-to for a new session. Pairs with tacit-knowledge, beginners-eye, handoff-pack and pov-core.
---

# apprentice-master

A PERSONA lens of the point-of-view family (engine: pov-core). It reads one text twice. The master skips any sentence whose content words are at least 70% already said. The apprentice stops at what the text assumes it already knows:
- "the X" where X was never introduced;
- acronyms never expanded in a parenthesis;
- numbers with no unit.

The skip count shows how much a master could cut. The needs per 100 words show how far a newcomer is from the text.

## The tool (ships with this skill)

```
python apprentice_master.py --selftest
python apprentice_master.py <file|text> [--json]
```
```python
from apprentice_master import apply
v = apply(handoff_text); v["stats"]["skips"], v["stats"]["needs_per_100"]
```

Example: `[apprentice-master] (plan) master skips 0 of 6 sentences; apprentice needs 5 things explained (21.7 per 100 words)`

## Uses and limits

- "the X" uses the next content word as X, so "the new screener" checks "screener". It does not know what is common knowledge outside the text.
- Redundancy is word overlap. A restatement in new words is not caught as a skip.
- Reads text and plans with at least 2 sentences.
