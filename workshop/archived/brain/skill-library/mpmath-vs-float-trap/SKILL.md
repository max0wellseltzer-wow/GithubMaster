---
name: mpmath-vs-float-trap
description: Find where a formula behaves differently in float64 than in arbitrary precision. Use this whenever a result involves large cancellations or tiny differences.
---

# mpmath-vs-float-trap

1. Evaluate the formula in float64 and in mpmath at 50 digits for a log-spaced range of inputs.
2. Print relative error per input.
3. Mark the inputs where error exceeds 1e-6.
4. State the range where float64 is trustworthy and that results outside it need the high precision route.

Parents: dark-frame (floor of the measurement) x hdr-view (wide magnitude range) x VERIFY validity domain

Status: Method only: not yet tested on this project.
