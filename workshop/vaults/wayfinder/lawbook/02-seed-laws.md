type: experiment
status: closed 2026-12-18
blocked-by: 1

## Question

Which 5 to 10 laws do the usage.txt rows already support on a held-out half (cost against turns, break-even of a cut, right-per-dollar by model, piece stacking, start load)?

TODO: what would answer it (a number, a file, Max's yes), and where to look first. Made 2026-12-18 by makeGHM.py.

## Resolution

15 seed laws fitted on a held-out half (`lawGHM.py fit`), strata by arm/sheet/model in the records. Proof: workshop/bench/laws.txt. cost~turns[sonnet] skill only +0.38 and its slope does not hold within arms.
