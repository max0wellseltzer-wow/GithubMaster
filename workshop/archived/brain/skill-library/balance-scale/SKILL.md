---
name: balance-scale
description: Weighs the pros against the cons of a text or plan in a two-sided ledger with weights from intensity words and numbers and reports the net tilt. Use this whenever Max is deciding whether to do something and has a mixed note of upsides and downsides. Pairs with sunk-cost-check, opponent-lawyer, mood-lens and pov-core.
---

# balance-scale

A VALUE lens of the point-of-view family (engine: pov-core). A mixed note leaves an impression; a scale gives a reading. The lens splits sentences into clauses (at but, however, although, semicolons), puts each on the PRO pan or the CON pan by cue words (a 'not' or 'never' in front flips the cue), and weighs it: x2 for an intensifier, x0.5 for a softener, +1 for a number. It reports the tilt and the PIVOT - the single item whose removal would change the verdict, the thing the decision really hangs on.

## The tool (ships with this skill)

```
python balance_scale.py --selftest
python balance_scale.py <file|text|plan> [--json]
```
```python
from balance_scale import apply
apply("should_we_launch.md")["stats"]["verdict"]   # tips PRO / tips CON / balanced
```
Example: `PIVOT: drop the pro 'It is a big win' (2) and the scale reads tips CON`

## Uses and limits

- Cue words come from a fixed lexicon of about 90 words. Domain words outside it leave a clause off the scale (counted in the summary).
- Weights are crude. The reading is a structure check of the note, not a decision.
- A clause with as many pro as con cues stays off the scale.
