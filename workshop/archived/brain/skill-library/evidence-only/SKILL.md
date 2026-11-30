---
name: evidence-only
description: Deletes every sentence that carries no evidence marker (number, source, measurement, citation label) and shows the surviving skeleton with the share of text that was unsupported. Use this whenever Max reads a long report and wants only what is backed by something. Pairs with source-labels, strip-adjectives, falsifier-view and pov-core.
---

# evidence-only

An OBLITERATE lens of the point-of-view family (engine: pov-core). It removes every sentence that offers nothing checkable and leaves the skeleton of what is backed. Evidence markers are a meaningful number, a source phrase, a measurement verb, a file path or URL, a citation label such as `[REAL: ...]` or `D157`, or quoted output. The view gives the skeleton, the share of characters cut, and the longest run of pure assertion.

## The tool (ships with this skill)

```
python evidence_only.py --selftest
python evidence_only.py <file|text> [--json]
```
```python
from evidence_only import apply
print(apply("report.md")["stats"]["skeleton"])
```
Example: `[evidence-only] (text) kept 3/7 sentences; 53% of the text had no evidence marker; longest unsupported stretch 3 sentence(s) [4, 5, 6]`

## Uses and limits

- A marker is not proof. "Sharpe was 3.4" survives because it has a number, even if the number is wrong. Pair with smell-test or falsifier-view to judge what remains.
- A bare small integer ("step 1") is not counted as evidence. Paths and labels are found by regex, so unusual formats can be missed.
