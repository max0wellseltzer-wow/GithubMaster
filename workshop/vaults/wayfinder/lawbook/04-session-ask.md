type: prototype
status: closed 2026-12-18
blocked-by: 2

## Question

Can a session ask the lawbook one question at decision time (cut now? which model? add this piece?) and get an answer with its error bar in under 100 tokens?

TODO: what would answer it (a number, a file, Max's yes), and where to look first. Made 2026-12-18 by makeGHM.py.

## Resolution

`lawGHM.py ask` answers under 100 tokens with a 68% range from held-out residuals. Proof: selftest and workshop/bench/lawGHM.py.
