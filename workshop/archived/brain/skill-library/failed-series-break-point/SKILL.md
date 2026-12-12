---
name: failed-series-break-point
description: Decode where a series expansion or sum stops matching its target and what the first bad term says. Use this whenever a series, product or approximation is reported to fail.
---

# failed-series-break-point

1. Compute partial sums or truncations against a high precision reference and print the error after each term.
2. Find the first term where the error stops shrinking or changes sign pattern.
3. Test three explanations at that term: radius of convergence, rounding loss, and a wrong coefficient.
4. Report the explanation the evidence supports before proposing any repaired series.

Parents: mathematical-analyst (convergence modes and remainder) x numerical-analyst (cancellation and truncation error) x fail-first

Status: Method only: not yet tested on this project.
