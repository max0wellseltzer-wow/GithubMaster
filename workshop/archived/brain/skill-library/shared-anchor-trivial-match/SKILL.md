---
name: shared-anchor-trivial-match
description: Detect a match that holds only because both sides start from the same source. Use this whenever two values agree and both came through the same function or file.
---

# shared-anchor-trivial-match

1. Trace each of the two values back to its first input with grep or a debugger.
2. If they meet at a shared function or file, mark the match as trivial.
3. Recompute one side from raw inputs by a different route.
4. Keep only the agreement that survives and report the rest as shared-anchor.

Parents: swiss-cheese (find what no gate catches) x conserve-check (agreement by an independent path) x STEERING

Status: Method only: not yet tested on this project.
