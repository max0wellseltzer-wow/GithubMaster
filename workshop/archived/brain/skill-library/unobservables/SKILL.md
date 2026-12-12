---
name: unobservables
description: Lists the claims or questions no available data source can answer (future, minds and intentions, counterfactuals, universal always and never, private information) apart from the observable ones, with optional field coverage. Use this whenever Max asks a research question or makes a plan whose answer might not be in any data. Pairs with falsifier-view, evidence-only, dark-matter and pov-core.
---

# unobservables

An EPISTEMIC lens of the point-of-view family (engine: pov-core). Some questions cannot be answered from any dataset, however large. The lens sorts each sentence or plan step into five unobservable classes: FUTURE (not happened yet), MIND (an intention or belief), COUNTERFACTUAL (the path not taken), UNIVERSAL (always or never, which data can refute but never confirm) and PRIVATE (information held by others). Everything left over is observable in principle. With `--opt fields`, those observable items are also checked against the data fields you actually have.

## The tool (ships with this skill)

```
python unobservables.py --selftest
python unobservables.py <file|text|plan> [--opt fields=close,volume,fill] [--json]
```
```python
from unobservables import apply
apply(["measure the fill rate", "what if we had used limit orders"], fields="fill,rate")["stats"]
# unobservable, observable, uncovered, classes
```
Example: `[unobservables] (text) 3 of 7 unanswerable by any data source (universal 2, future 1, mind 1, private 1)`

## Uses and limits

- Classes come from fixed word patterns, so "will" as a noun or a quoted "never" is misread. Read each flagged line yourself.
- An unobservable claim can still be scored later: a FUTURE claim gets checked by a forward record. The lens means no data can answer it now.
- Field coverage is matching by plain word overlap.
