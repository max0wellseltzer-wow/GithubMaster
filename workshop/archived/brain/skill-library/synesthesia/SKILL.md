---
name: synesthesia
description: Maps each number of a series to a quantile bucket word and each sentence of a text to a numeric feature vector, then reports the word melody, its run-length phrase and the sentences that jump out on any sense channel. Use this whenever Max wants a series heard as words or a note felt as numbers. Pairs with sonify, texture-view, squint and pov-core.
---

# synesthesia

A SENSE lens of the point-of-view family (engine: pov-core). It crosses the senses. Numbers become words: each value of a series is heard as one of five quintile tones (deep, low, mid, bright, piercing), compressed into a phrase, and two-bucket leaps are named. Words become numbers: each sentence becomes a five-channel vector (words, mean word length, digit share, capital share, punctuation share), and the sentences that are loud or hushed on any channel (|z| >= 1.5) are named.

## The tool (ships with this skill)

```
python synesthesia.py --selftest
python synesthesia.py <file|text|values> [--json]
```
```python
from synesthesia import apply
v = apply([100, 101.2, 98.2, 104.8]); v["stats"]["tones"]          # series -> tone index per value
v = apply(note_text); v["stats"]["vectors"]                        # text -> one 5-number vector per sentence
```
Items are heard column by column (each numeric column becomes a melody over the items).

Example: `[synesthesia] (series) 24 values heard as 12 notes; 2 leaps; ends on 'piercing'`

## Uses and limits

- Quintile buckets are relative to the subject itself. "Piercing" means top fifth of this series, not high in any absolute sense.
- The text channels are surface features. They find the odd sentence out, not what it means.
- Needs at least 5 values or 3 sentences. Code subjects are refused.
