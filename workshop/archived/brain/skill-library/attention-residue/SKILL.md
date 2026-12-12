---
name: attention-residue
description: Finds topics a transcript keeps returning to after it moved on and that never reach a done word, ranked by re-mentions. Use this whenever Max reads a long session transcript and wants the unfinished threads that keep pulling attention back. Pairs with promise-ledger, momentum, session-ledger and pov-core.
---

# attention-residue

A SUBCONSCIOUS lens of the point-of-view family (engine: pov-core). An unfinished task leaves residue: attention keeps drifting back to it even after the conversation moved on. This lens counts, for every topic word, how often it RETURNS after an absence of more than `gap` turns, and whether any turn naming it also carries a done word (done, fixed, landed, merged, resolved...). Topics with at least two returns and no closure are the residue, ranked by returns and recency.

## The tool (ships with this skill)

```
python attention_residue.py --selftest
python attention_residue.py <transcript file|text> [--opt gap=2] [--opt min_returns=2] [--json]
```
```python
from attention_residue import apply
[f["topic"] for f in apply("transcript.txt")["findings"]][:5]
```
Example: `'vpn' pulled back 2x (3 mentions, units [0, 4, 9]), never closed; last at unit 9`

## Uses and limits

- Topics are single words, so one thread named two ways ("vpn", "tunnel") splits in two.
- A done word anywhere in a turn closes every topic in that turn, even when it was about something else.
- Units are lines; a transcript with long multi-paragraph turns should be pre-split one turn per line.
