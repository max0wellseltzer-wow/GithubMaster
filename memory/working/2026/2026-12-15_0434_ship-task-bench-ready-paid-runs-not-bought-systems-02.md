---
type: working
date: 2026-12-15T04:34:03Z
generated: { by: claude-code, at: 2026-12-15T04:34:03Z }
verified:
sources:
stale_after: 
---
# Ship task bench ready, paid runs not bought (systems 02)

2026-12-15: systems ticket 02 (breath.ship vs by hand) has its bench in workshop/vaults/wayfinder/systems/ship-task/ (sheet ship-exam.toml, q hand/tool, stub/gh on PATH, seed = empty folder). Plan window seven-day 92% stopped it. To buy: mkdir -p /tmp/ship-seed && PATH="$PWD/workshop/vaults/wayfinder/systems/ship-task/stub:$PATH" python -B workshop/bench/benchGHM.py --exam /tmp/ship-seed --questions workshop/vaults/wayfinder/systems/ship-task/ship-exam.toml --model sonnet --arm bare  (x3-5), compare usage.txt rows by q, then write Resolution and makeGHM close systems 02-ship-cycle.
