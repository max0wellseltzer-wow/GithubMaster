---
name: johari-sort
description: Sorts claims or items into known-knowns, known-unknowns, unknown-knowns and unknown-unknowns from a stated-confidence axis and a verified-evidence axis, naming the blind spots where confidence outruns evidence. Use this whenever Max reviews what a project or note thinks it knows. Pairs with calibration-check, skeptic-eye, negative-space and pov-core.
---

# johari-sort

An EPISTEMIC lens of the point-of-view family (engine: pov-core). It sorts what a subject claims to know into four panes using two axes: stated confidence and verified evidence.
- known-known: confident and evidenced.
- known-unknown: hedged and unevidenced, the gaps the subject admits.
- unknown-known: hedged but evidenced, so the subject knows more than it claims.
- unknown-unknown: confident but unevidenced, the blind spots.

For text, confidence comes from hedge and booster words, and evidence from numbers, sources and measurement words. For items, both come from numeric columns.

A plain statement of absence ("There is NO known edge.", "no X found", "there is no Y") reports a null result, not a confident positive claim, however loudly it is written. Its confidence follows its evidence: a measured null is a known-known, a bare one is a known-unknown, and it is never a blind spot.

## The tool (ships with this skill)

```
python johari_sort.py --selftest
python johari_sort.py <file|text> [--opt conf=confidence --opt evid=evidence] [--json]
```
```python
from johari_sort import apply
v = apply(note); v["stats"]["counts"], v["stats"]["blind_spots"]
```

Example: `[johari-sort] (text) 7 claims on [hedge/booster words / number-source-measurement markers]: known-known 2, known-unknown 1, unknown-known 1, unknown-unknown 3; blind-spot share 43%`

## Uses and limits

- Evidenced means a marker is present, not that the evidence is good. A made-up number still counts.
- Item columns split at 0.5 when the values lie in 0..1, otherwise at the median.
- Reads text, plans and items. A series is refused.
