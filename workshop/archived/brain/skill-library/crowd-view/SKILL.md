---
name: crowd-view
description: Aggregates a set of forecasts into the crowd mean and median, measures diversity and checks the diversity prediction theorem against a known outcome, listing the individuals who beat the crowd. Use this whenever Max compares several forecasts, models or sessions guessing the same number. Pairs with calibration-check, signal-fusion, outside-view and pov-core.
---

# crowd-view

A PLURAL lens of the point-of-view family (engine: pov-core). It reads a set of individual forecasts as one crowd. The crowd's answer is their mean (and median), and the crowd's diversity is their variance. When the outcome is known, it checks Page's diversity prediction theorem exactly (crowd error = mean individual error - diversity), lists who beat the crowd and gives the crowd's rank. When it is not known, it reports the median-mean gap, MAD outliers and the most influential forecaster (the largest leave-one-out shift).

## The tool (ships with this skill)

```
python crowd_view.py --selftest
python crowd_view.py <file|values> [--opt truth=1.5] [--opt column=forecast] [--json]
python crowd_view.py 8 10.8 12 14 5.2 --opt truth=11      # values: comma- or space-separated numbers
```
```python
from crowd_view import apply
v = apply([8, 10.8, 12, 14, 5.2], truth=11); v["stats"]["beat"], v["stats"]["crowd_error"]
v = apply(items)        # first numeric column = forecasts; an item labelled truth/actual is the outcome
```

Example: `[crowd-view] (items) crowd of 5: mean 0.66, median 0.8, diversity 0.13; most influential pm-calibration`

## Uses and limits

- The theorem holds for squared error of the mean, always. It says nothing about whether the crowd is calibrated.
- The forecasts must be of the same number. Mixed units make diversity meaningless.
- Paper-only for trading: it scores forecasts and does not produce one. Needs 3 or more forecasts.
