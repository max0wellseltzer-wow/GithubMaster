---
name: relation-hit-trial-count
description: Count how many bases and tolerances were tried before one integer relation hit and report the trial count. Use this whenever a relation is found after several attempts.
---

# relation-hit-trial-count

1. List every basis, tolerance and coefficient bound tried, including failures.
2. Estimate how many relations of that size would match by chance at the stated tolerance, using a script on random values.
3. Compare the hit residual with random-value residuals.
4. Report the hit as a lead if the random control also finds hits.

Parents: fdr-control (correct for many tests) x crowd-view (aggregate individual attempts) x S6 and yield principle

Status: Method only: not yet tested on this project.
