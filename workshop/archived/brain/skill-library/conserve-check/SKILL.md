---
name: conserve-check
description: Prove a transformation preserves the quantities it must not change - declare conserved quantities (row count, total, a checksum, a multiset size) and verify each survives a before/after, naming any that drifted. Use this whenever Max refactors code and wants behavior preserved, runs an ETL/migration/transform and must not lose or double rows, reshapes data and needs the totals to tie out, or asks "did that change anything it shouldn't have?". Pairs with clone-check and fast-path-proof.
---

# conserve-check

Physics has conservation laws - a trustworthy process leaves certain quantities exactly unchanged, and a violation is how you know something broke. Software transformations have the same invariants: a refactor conserves behavior, a migration conserves the row count and the total, a reshape conserves the multiset. Most silent data bugs are a conserved quantity quietly violated - a row dropped, a total drifting by a rounding error, a category vanishing. This makes the invariant explicit and checks it.

## The tool (ships with this skill)

`conserve_check.py` - pure stdlib, deterministic, selftest 6/6:

```
from conserve_check import conserves
r = conserves(before_state, after_state, {"count": len, "sum": sum, "max": max})
# r = {all_conserved, violated: [names], quantities: {name: {before, after, delta, conserved}}}
python conserve_check.py --selftest
```

Each quantity is a function `state -> number`. A transformation "conserves" it iff the before and after values match within tolerance; `violated` names any that drifted.

## What to declare as conserved

Pick the quantities that MUST hold for this transformation to be correct: row/record count across a migration, the grand total across a reshape, a multiset size to catch a silent dedup, a hash to catch any change at all. Declaring them turns an implicit assumption into a check that fails loudly. `conserve-check` verifies a SPECIFIC quantity survives a transformation; when you need to prove a copy is *fully* identical to its source (not just that one quantity matches), use `clone-check`, and for a fast path that must equal a slow path, `fast-path-proof`.
