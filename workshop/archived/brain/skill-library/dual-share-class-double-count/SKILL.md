---
name: dual-share-class-double-count
description: Finds share classes of one company such as the two Alphabet tickers that sit in a universe as independent names and lifts their correlation. Use this whenever a scan reports multiple hits.
---

# dual-share-class-double-count

1. Compute pairwise daily return correlation on a universe's hit symbols.
2. List pairs with correlation above 0.98.
3. Count independent clusters instead of tickers.
4. State the assumption that hits are independent and the cluster count that replaces it.

Parents: cov-shrinkage (stable covariance) x copula-dependence (correlation beyond one number) x P3-single-point-of-failure

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.
