---
name: counting-function-fit
description: Compute the counting function of an object and compare it with candidate asymptotic forms. Use this whenever objects are listed by size, height or index.
---

# counting-function-fit

1. Compute the counting function N(x) exactly up to a bound with a script.
2. Fit N(x) against x, x log x and x^a, printing the residual for each.
3. Check that the error term does not grow faster than the main term.
4. Submit the best form to `pk.py oeis` if N is integer-valued.

Parents: count-min-sketch (counts by size bucket) x cumulative-view (running total against the fitted form) x S7 counting function

Status: Method using protocol-kit's commands; not yet tested on this project.
