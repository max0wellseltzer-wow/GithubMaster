---
name: cheapest-falsifier-first
description: Rank the available checks by cost and run the one most likely to break the claim first. Use this whenever several checks exist and a long one is tempting.
---

# cheapest-falsifier-first

1. List the checks with their cost in seconds, using `tests.json` timings if present in `tv-tests/tests.json`.
2. Rank by probability of failure divided by cost.
3. Run the top one and read its output before the next.
4. Stop at the first failure and record it, because the claim is already falsified.

Parents: long-check-economy (cheap gates before long checks) x predict-then-run (write expectation first) x VERIFY

Status: Method only: not yet tested on this project.
