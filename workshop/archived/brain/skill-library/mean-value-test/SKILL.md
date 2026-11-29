---
name: mean-value-test
description: Measure the mean value of an arithmetic or analytic function over growing windows and see whether it converges. Use this whenever a function's average behaviour is asserted.
---

# mean-value-test

1. Compute the function at integers up to a bound and keep running means with Welford.
2. Print the mean at windows N, 2N, 4N, 8N.
3. Check whether the difference between windows shrinks and at what rate.
4. State the limit as a lead only if three doublings agree.

Parents: welford-stats (exact running mean and variance) x hdr-view (wide range of window sizes on one scale) x S7 mean value

Status: Method only: not yet tested on this project.
