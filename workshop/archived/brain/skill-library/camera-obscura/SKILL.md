---
name: camera-obscura
description: Reconstructs the inputs a system must have seen from its outputs alone (implied sample sizes from fractions, implied tick size and precision, implied input range and file or env reads in code). Use this whenever Max has only a result table, a report or a series and asks what produced it. Pairs with fermi-estimate, mark-recapture, x-ray and pov-core.
---

# camera-obscura

An AROUND lens of the point-of-view family (engine: pov-core). A camera obscura rebuilds the outside scene from the light that gets through a hole. This lens rebuilds a system's unseen inputs from the outputs it printed. Rates and percentages give the smallest sample size n for which every printed value equals k/n within rounding: .333/.667/.5 imply 6, and 12.5% with 37.5% imply 8. Numbers give their printed precision, the implied tick (the gcd of the gaps), the range and the number of distinct levels. Code gives what it must read: files, env vars, argv, stdin, URLs, and the parameters of each entry function.

## The tool (ships with this skill)

```
python camera_obscura.py --selftest
python camera_obscura.py <items.json|table.csv|series|text|code.py> [--opt max_n=1000] [--json]
```
```python
from camera_obscura import apply, implied_n
implied_n([0.333, 0.667, 0.5], [3, 3, 1])   # -> 6
```
Example: `[camera-obscura] (items) 2 reconstruction(s) of the unseen inputs; 'hit' implies a sample of 6`

## Uses and limits

- An implied n is a lower bound: the true sample is a multiple of it, or the values are not k/n at all. Values printed coarsely fit many small n, so trust implied sizes only for 3+ printed digits.
- Precision is read from Python's float repr. Trailing zeros lost in parsing (0.30 becomes 0.3) lower the detected precision.
- The code reconstruction finds only literal call patterns (open, read_csv, getenv, environ.get, input, argv, http strings).
