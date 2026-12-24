type: research
status: closed 2026-12-19
blocked-by: 1,3

## Question

What is the smallest set of runs another repo, model or harness must make to confirm or refute one law there, and how does its result come back as a row?

TODO: what would answer it (a number, a file, Max's yes), and where to look first. Made 2026-12-18 by makeGHM.py.

## Resolution

`lawGHM.py replicate LAW` prints the plan: half the runs at each end of the law's x range, n = max(20, (2 Z sd / (tol d))^2)
with d = ln(hi/lo) and tol 0.1 for loglog slopes (half the law's own slope for linlog). Today: cost~turns[haiku] 24 runs,
[sonnet] 86, pright~turns[haiku] 64 (retired 2026-12-23: it does not hold on an exam it never saw, so nothing to replicate). Each run comes back as one JSON line (`{"model", x, y-field}`); `replicate LAW --rows F
--where W` scores them into one row of workshop/bench/replications.txt: confirmed, refuted, unsettled, level-differs (the
slope holds, the line's level does not: another price sheet) or too-few. Proof: selftest plants all four outcomes.
