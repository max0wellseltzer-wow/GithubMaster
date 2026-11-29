---
name: detector-not-the-drift
description: Check that the drift detector or ledger is not itself consuming the session. Use this whenever the logging, tagging or tooling takes more turns than the mathematics.
---

# detector-not-the-drift

1. Run `python ../protocol-kit/scripts/pk.py ledger LOG` and read the OBJECT versus META counts.
2. Count turns spent on logging in the last ten turns.
3. If more than a third, move to a lighter log and say so to Max.
4. Return to the pinned object-level goal.

Parents: code-kaleidoscope (several cheap lenses on one artifact) x heredoc-promoter (spot repeated scripted chores) x DRIFT detector must not become the drift

Status: Method using protocol-kit's commands; not yet tested on this project.
