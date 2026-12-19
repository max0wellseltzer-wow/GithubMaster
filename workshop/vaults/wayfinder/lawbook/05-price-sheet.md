type: prototype
status: closed 2026-12-18
blocked-by: 2

## Question

Can the laws price a team (people, sessions a day, task mix, model) in dollars a month with a range, and say which piece pays back first?

TODO: what would answer it (a number, a file, Max's yes), and where to look first. Made 2026-12-18 by makeGHM.py.

## Resolution

`lawGHM.py price` prints dollars a month with a range and the arms that pay back per RIGHT vs bare. Missing: install cost per piece. Proof: selftest, price monotone in people.
