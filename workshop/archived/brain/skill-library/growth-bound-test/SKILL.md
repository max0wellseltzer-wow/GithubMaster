---
name: growth-bound-test
description: Test a claimed growth bound by hunting for the largest violation. Use this whenever a text claims f(n) is at most C times g(n).
---

# growth-bound-test

1. Define the ratio f(n)/g(n) and compute it for n up to the largest feasible.
2. Print the maximum and where it occurs.
3. If the maximum is at the edge, extend the range once and re-run.
4. Report whether the constant C stays valid and what range was covered.

Parents: theoretical-computer-scientist (complexity bounds) x titration (binary search for a crossing) x S4 cheap decider

Status: Method only: not yet tested on this project.
