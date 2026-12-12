---
name: outside-view
description: Regresses a case estimate toward its reference-class base rate with the predicted-versus-actual correlation, reporting the case percentile, the shrunk estimate and the shrinkage share. Use this whenever Max has an estimate for one strategy or job and a record of similar ones. Pairs with inside-view, calibration-check, winners-curse and pov-core.
---

# outside-view

An EPISTEMIC lens of the point-of-view family (engine: pov-core). It moves the view from inside the case to the class of similar cases. It applies Kahneman and Tversky's correction: adjusted = base + r x (estimate - base). If the reference class carries predicted and actual columns, r is their measured correlation. Otherwise r is given or assumed at 0.5, and the output says ASSUMED. It also shows where the estimate sits in the class and what share of the class ever reached it.

## The tool (ships with this skill)

```
python outside_view.py --selftest
python outside_view.py <file|values> --opt estimate=2.0 [--opt r=0.4] [--opt column=sharpe] [--json]
python outside_view.py 1.1,0.4,0.8,0.9,0.1 --opt estimate=2.0      # values: comma- or space-separated numbers
```
```python
from outside_view import apply
v = apply(past_strategies, estimate=2.0, r=0.3); v["stats"]["adjusted"], v["stats"]["percentile"]
v = apply(rows_with_predicted_and_actual + [{"name": "case", "predicted": 5.5}])   # r measured, case from the item
```

Example: `[outside-view] (items) estimate 2 regressed to 1.062 toward base 0.66 with r 0.30`

## Uses and limits

- The answer is only as good as the reference class. A wrong class gives a confidently wrong base.
- The linear shrink assumes roughly normal outcomes. Fat tails make it too generous to extremes.
- Paper-only for trading: it corrects an estimate and does not make a forecast. Needs 3 or more reference outcomes.
