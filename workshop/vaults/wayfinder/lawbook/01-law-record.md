type: spec
status: closed 2026-12-18
blocked-by: none

## Question

What is the smallest record that makes a law checkable: equation, fitted constants, validity range, held-out error, kill test, source rows?

TODO: what would answer it (a number, a file, Max's yes), and where to look first. Made 2026-12-18 by makeGHM.py.

## Resolution

Record fields are listed in the docstring of workshop/bench/lawGHM.py; records live in workshop/bench/laws.txt. Proof: `python -B workshop/bench/lawGHM.py --selftest` prints OK.
