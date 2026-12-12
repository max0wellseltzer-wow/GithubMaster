---
name: truncate-causal
description: Prove an indicator function doesn't peek ahead - delete later data and check past values don't move. Use on any new signal or column, not only the final indicator.
---

# truncate-causal

`python -I -B scripts/causal.py MODULE.py FUNCTION FILE.csv COL`: FUNCTION takes a list of floats and returns a list of the same length. Only run modules you trust; this executes the file.

Parents: edge-adversary's look-ahead test x trap X6

Status: Tool: its selftest passes; its usefulness here is not yet measured.
