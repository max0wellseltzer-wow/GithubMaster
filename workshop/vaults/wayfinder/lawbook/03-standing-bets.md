type: prototype
status: closed 2026-12-18
blocked-by: 1,2

## Question

Can each law place its own bet in forecasts.txt before every bench run, and retire itself when it scores worse than the no-law baseline?

TODO: what would answer it (a number, a file, Max's yes), and where to look first. Made 2026-12-18 by makeGHM.py.

## Resolution

`lawGHM.py bet ARM SHEET --model M` writes the cost law bet in forecastGHM format. Proof: selftest reads it back. No bench run yet, so no score.
