---
name: rack-focus
description: Re-read the same sentences with focus shifted from subject A to subject B and list which claims stay, which drop out and which appear. Use this whenever Max wants to compare how a text treats two subjects (two strategies, two tools, two people). Pairs with depth-of-field, fixation-point and parallax.
---

# rack-focus

A FOCUS lens of the point-of-view family (engine: pov-core). Like a camera pulling focus from one actor to another in the same shot, it keeps the text fixed and moves the subject. It reports the sentences that name both subjects (stay), the ones only about A (drop out), the ones only about B (come into focus), and the words said only of A, only of B, and of both. Lopsided coverage shows up in the sentence counts.

## The tool (ships with this skill)

```
python rack_focus.py --selftest
python rack_focus.py <file|text> --opt a=trend --opt b=reversion [--json]
```
```python
from rack_focus import apply
v = apply(notes, a="Alpaca", b="Kraken"); v["stats"]["only_a"], v["stats"]["only_b"]
```
Example: `[rack-focus] (text) rack trend -> reversion: 3 vs 3 sentences, 1 shared; balanced`

## Uses and limits

- A subject is matched by its first 5 letters, so 'trend' also matches 'trends' and 'trendy'. Pronouns that refer to a subject are not resolved.
- Without a and b it racks between the two most frequent content words, which can be dull on short texts. Name the subjects.
