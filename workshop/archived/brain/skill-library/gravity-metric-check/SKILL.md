---
name: gravity-metric-check
description: Verify that a stated metric solves the stated field equations by computing curvature symbolically or numerically. Use this whenever a text proposes a metric.
---

# gravity-metric-check

1. Copy the metric and signature from the source.
2. Compute the Ricci tensor with sympy and compare it with the stated source terms.
3. Check a limit such as flat space far away.
4. Report the residual components that do not vanish.

Parents: gravitational-physicist (curvature) x gravitational-wave-astronomer (strain-scale limit) x VERIFY second independent route

Status: Method only: not yet tested on this project.
