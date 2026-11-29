---
name: presupposition-scan
description: Extracts presupposition triggers in a text (again, still, stop, realize, even, definite descriptions) and states the background claim each one takes for granted. Use this whenever Max reads a question or claim that sneaks in an assumption with words like again or still. Pairs with smuggled-premise, skeptic-eye, read-as-spec and pov-core.
---

# presupposition-scan

An EPISTEMIC lens of the point-of-view family (engine: pov-core). A sentence can be denied and still leave its background standing: "the job did not fail again" still takes for granted that it failed before. This lens shifts the view from what a text asserts to what it silently assumes, by finding the linguistic triggers that carry presuppositions and writing out the claim each one needs.

## The tool (ships with this skill)

```
python presupposition_scan.py --selftest
python presupposition_scan.py <file|text> [--json]
```
```python
from presupposition_scan import apply
[f["what"] for f in apply("notes.md")["findings"] if f["type"] == "iterative"]
```
Example: `'again' (iterative) presupposes 'the nightly job fails' has happened before`

Trigger types: iterative, continuation, change-of-state, factive, scalar, additive, why-question, comparative, definite.

## Uses and limits

- Heuristic regex parsing, not a grammar. The clause it quotes is the comma-bounded span around the trigger, so long sentences give rough clauses.
- Definite descriptions are flagged on first mention only. Generic uses ("the market") show up too.
- It lists the assumptions. Whether one is false is for skeptic-eye or smuggled-premise to judge.
