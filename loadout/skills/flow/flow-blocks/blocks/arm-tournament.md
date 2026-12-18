---
name: arm-tournament
kind: check
does: Run every arm on the held-out exam for N rounds, order shuffled each round, one row per run.
in: last
out: rows.jsonl
cost: 3
---
`python3 -B {{GHM}}/workshop/research/2026-12-17_start-layers/heldout/tally_arms.py ROUNDS ARM ...` (TALLY_HARD=1 for three sessions, TALLY_MODEL=haiku|sonnet).
Same session runner and flags as every bench row (benchGHM.exam_ask, project,local, implements). Run in the background;
read rows only when done.
