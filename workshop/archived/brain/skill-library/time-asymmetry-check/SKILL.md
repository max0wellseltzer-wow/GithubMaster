---
name: time-asymmetry-check
description: Tests whether a series is time asymmetric so a pattern works in one direction only. Use this whenever a pattern is claimed on a chart.
---

# time-asymmetry-check

1. Compare skew of differences forward and reversed against a shuffle null.
2. Find the largest jumps in order.
3. If the pattern lives in the jumps, test it without them.
4. Report the p-value.

Parents: rewind (forward versus reversed skew) x saccade-scan (largest changes in order) x VERIFY

Status: Method only: not yet tested on this project.
