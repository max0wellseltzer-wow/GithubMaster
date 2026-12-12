---
name: formula-vs-numerics-diff
description: Compare a closed form claimed in text with direct numerical evaluation at several arguments. Use this whenever a text states an exact formula for an integral or sum.
---

# formula-vs-numerics-diff

1. Copy the formula and the definition of the quantity it equals.
2. Evaluate the quantity by quadrature or direct summation at three arguments.
3. Evaluate the closed form at the same points and print the residuals.
4. Report the formula as S1 if residuals are tiny, FAILED if not.

Parents: decorative-check (formula must beat a trivial baseline) x welford-stats (residual statistics) x VERIFY second independent route

Status: Method only: not yet tested on this project.
