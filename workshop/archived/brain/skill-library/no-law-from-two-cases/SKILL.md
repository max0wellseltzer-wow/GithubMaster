---
name: no-law-from-two-cases
description: Block a rule or general statement about code built from two examples. Use this whenever Claude writes always, never or every after seeing two instances.
---

# no-law-from-two-cases

1. Count the instances behind the general statement.
2. If under five, rewrite it as a pattern seen in k of n.
3. Search the repo with `grep -rn` for a counterexample matching the general form.
4. Tag it S2 and name the grep as its decider.

Parents: event-stacking (pool many faint cases) x seasonality-test (permutation p-value) x GRADES

Status: Method only: not yet tested on this project.
