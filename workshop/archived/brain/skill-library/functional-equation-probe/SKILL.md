---
name: functional-equation-probe
description: Test numerically whether a function satisfies a suspected functional equation. Use this whenever a function or series appears to relate its values at x and 1-x, 1/x or 2x.
---

# functional-equation-probe

1. Write the candidate relation f(g(x)) = h(x, f(x)) with g and h explicit.
2. Evaluate both sides at 20 points at doubled precision and print the maximum residual.
3. If the residual is not near zero at certified digits, try the two nearest variants with a changed factor.
4. Grade S1 only after a second implementation of f agrees.

Parents: phase-fold (overlay values at related points) x escape-velocity (margin of a residual from zero) x S7 functional equation

Status: Method only: not yet tested on this project.
