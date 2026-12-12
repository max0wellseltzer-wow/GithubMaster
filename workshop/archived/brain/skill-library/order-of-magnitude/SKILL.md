---
name: order-of-magnitude
description: Rounds every number in a subject to its power of ten and lists the distinctions that vanish and the ones that survive. Use this whenever Max is comparing numbers that may differ only in noise and wants the coarse picture. Pairs with fermi-estimate, powers-of-ten and pov-core.
---

# order-of-magnitude

A **blur** lens with a physicist's squint. It snaps every number to its nearest power of ten and asks which differences are still visible. If 0.18 and 0.30 become the same class, arguing over them may be arguing over noise. If one item jumps a class, that difference is real at any precision.

## The tool (ships with this skill)

`order_of_magnitude.py`: pure stdlib on top of pov-core. Selftest 6/6.

```
python order_of_magnitude.py <file|text|series|items.json> [--json]
python order_of_magnitude.py --selftest
from order_of_magnitude import apply, klass
```

Example (pov-core probe items):

```
[order-of-magnitude] (items) 18 of 30 distinctions (60%) vanish at power-of-ten resolution
  - sharpe 1e0: trend, reversion, carry, momentum become one (raw 0.4 to 1.1)
```

A class is the sign plus 10^round(log10|v|), so the class line falls at sqrt(10) = 3.16 times each power of ten. Zero is its own class. Text uses every number in it, a series its values, and items each numeric column on its own.

## Uses and limits

- Round-in-log is one choice; floor-of-log would put 9.9 and 1.0 together instead. Numbers that sit near a class line flip class easily.
- It counts which distinctions vanish, not whether they matter. A 2x difference in fees is real even though it stays in one class.
- Paper-only for trading numbers.
