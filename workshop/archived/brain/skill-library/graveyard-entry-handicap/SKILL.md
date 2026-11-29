---
name: graveyard-entry-handicap
description: Scores how costly each graveyard kill would have been to fake or get wrong. Use this whenever the reliability of a buried verdict matters before it blocks new work.
---

# graveyard-entry-handicap

1. For each entry in GRAVEYARD.md note whether the kill came from forward data, a reproduction or a single backtest.
2. Mark entries with a single backtest as weak kills.
3. For weak kills, name the decider that would confirm them.
4. Output a table with entry, evidence kind and decider.

Parents: handicap-test (cost of faking evidence) x gate-registry (armed only after proof) x HONESTY

Status: Method only: not yet tested on this project.
