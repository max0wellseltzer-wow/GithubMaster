---
name: pre-registered-residual-chase
description: Write the expected value of a quantity before computing it and chase the largest unexplained residual. Use this whenever a model makes numeric predictions that can be compared with data.
---

# pre-registered-residual-chase

1. Write predictions in a file with a timestamp.
2. Compute the real values and the residuals.
3. Rank residuals by size in units of the expected error.
4. Investigate only the largest and report whether it has an explanation.

Parents: hr-diagram (robust residual from a fitted main line) x escape-velocity (margin by which a rule could flip) x S5 pre-register expectation

Status: Method only: not yet tested on this project.
