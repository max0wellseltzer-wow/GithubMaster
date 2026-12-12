---
name: monte-carlo-error-bar
description: Attach a proper error bar to a Monte Carlo estimate and compare it with the claimed precision. Use this whenever a probability or integral is estimated by sampling.
---

# monte-carlo-error-bar

1. Rerun the estimate in batches.
2. Compute batch mean and standard error.
3. Compare with the number of digits claimed.
4. Report the digits the sample supports.

Parents: welford-stats (stable variance) x astrostatistician (uncertainty with selection) x VERIFY residual printed

Status: Method only: not yet tested on this project.
