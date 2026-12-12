---
name: inside-view
description: Builds a bottom-up estimate of a plan by parsing each step's duration or a low-likely-high triple, summing PERT means and variances, imputing unestimated steps and naming the steps that drive the spread. Use this whenever Max asks how long a multi-step plan will take. Pairs with outside-view, fermi-estimate, ablation-ladder and pov-core.
---

# inside-view

An EPISTEMIC lens of the point-of-view family (engine: pov-core). It estimates a plan from its own parts. Each step's duration is read as a triple ("2-4-12h"), a range ("1-2 days") or a single figure ("30 min"). Steps with no figure are imputed at the median step and flagged. PERT means and variances are summed into a total, a standard deviation and a P80. The steps that drive the variance are named, along with the share of the total that is imputed rather than estimated. Feed the total to outside-view to correct it.

## The tool (ships with this skill)

```
python inside_view.py --selftest
python inside_view.py <file|text> [--json]
```
```python
from inside_view import apply, parse
v = apply(["download bars 1-2-3h", "rebuild the cache 2-4-12h", "run the screener 30 min", "tell Max"])
v["stats"]["total_h"], v["stats"]["p80_h"], v["stats"]["imputed_share"]
```
Items may carry low / likely / high (or optimistic / most_likely / pessimistic, or hours) columns.

Example: `[inside-view] (plan) bottom-up 11.6h (sd 1.7, P80 13.1h) over 6 steps; 2 imputed (26% of the total); spread driver: rebuild the cache 2-4-12h`

## Uses and limits

- The sd assumes steps are independent. Real plans correlate (one bad day delays everything), so the true spread is wider.
- A day counts as 8 working hours and a week as 40.
- A plan with no durations at all is refused rather than guessed.
