---
name: base-rate-view
description: Combines a base rate with a test's hit rate and false-alarm rate by Bayes rule into a posterior and reports how far the naive reading overshoots it. Use this whenever Max sees a signal fire or a detector flag and wants the real chance it is right. Pairs with outside-view, calibration-check, winners-curse and pov-core.
---

# base-rate-view

An EPISTEMIC lens of the point-of-view family (engine: pov-core). It puts the population underneath the evidence. Given a base rate, a hit rate and a false-alarm rate, Bayes rule gives P(true | flag). The lens reports that posterior, P(true | no flag), the overshoot of the naive reading that takes the hit rate as the answer, the flags per true hit, and a 1000-case natural-frequency table. If a text gives evidence but no base rate, the lens says no posterior can be had and lists the evidence numbers that are left without a base rate.

## The tool (ships with this skill)

```
python base_rate_view.py --selftest
python base_rate_view.py <file|text|json> [--json] [--opt prior=0.02 --opt hit=0.9 --opt false_alarm=0.1]
```
```python
from base_rate_view import apply, bayes
bayes(0.02, 0.9, 0.1)["posterior"]                 # 0.155
apply([{"name": "breakout", "base_rate": 0.05, "hit": 0.7, "fpr": 0.2}])
```
Example: `text: base 2.0%, hit 90%, false alarm 10.0% -> P(true|flag) 15.5% (naive 90%, overshoot +74.5%); per 1000: 18.0 true hits vs 98.0 false alarms`

## Uses and limits

- It assumes the hit and false-alarm rates are known and stable. If they come from a backtest, they carry their own selection cost (see deflated-sharpe).
- Text parsing only recognises rates written as percentages next to their names.
- Paper-only: it scores signals and never trades them.
