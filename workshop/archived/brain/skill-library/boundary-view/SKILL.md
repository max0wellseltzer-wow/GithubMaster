---
name: boundary-view
description: Collects the items or points sitting within a band around a decision threshold and measures how many decisions flip if the threshold moves by that band. Use this whenever Max applies a cutoff and wants to see the borderline cases. Pairs with hysteresis, triple-barrier and pov-core.
---

# boundary-view

A **focus** lens aimed at the line itself. A cutoff produces two clean groups, pass and fail, and hides the crowd standing on the line. This lens collects that crowd. It also measures fragility: how many decisions flip if the line slides one band.

## The tool (ships with this skill)

`boundary_view.py`: pure stdlib on top of pov-core. Selftest 6/6.

```
python boundary_view.py <items.json|series> [--opt field=sharpe] [--opt threshold=0.5] [--opt band_sd=0.25] [--opt whip=2] [--json]
python boundary_view.py --selftest
from boundary_view import apply
```

Example (pov-core probe series):

```
[boundary-view] (series) 5 of 24 sit within 0.25 sd of value = 103.2; fragility 17%
  - #4: value 103.1 is 0.03 sd from the line (fail)
```

A decision is value >= threshold. The threshold defaults to the median and the band to 0.25 sd. Fragility is the larger of the two flip counts (line moved up or down one band) divided by n. A series also gets threshold crossings and whipsaws, meaning crossings reversed within `whip` steps.

## Uses and limits

- One field, one threshold. A multi-criteria rule needs one run per criterion.
- The band is in standard deviations of the whole set. A skewed field can make the band look too narrow on one side.
- Paper-only for signal thresholds. For a dead-band against whipsaw, use hysteresis.
