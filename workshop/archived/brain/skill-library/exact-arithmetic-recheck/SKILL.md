---
name: exact-arithmetic-recheck
description: Recheck a floating-point finding in exact rational or integer arithmetic. Use this whenever a result concerns integers, rationals or equality.
---

# exact-arithmetic-recheck

1. Find where floats enter the computation.
2. Rewrite with Fraction or sympy so every step is exact.
3. Compare results and print the first difference.
4. If equality was claimed from floats, report exact-equal or not.

Parents: cryptographer (exact modular arithmetic) x rising-sequences (exact facts used to audit a routine) x VERIFY second independent route

Status: Method only: not yet tested on this project.
