---
name: cross-run-determinism
description: Run a script twice and compare outputs so hidden randomness or clocks show up. Use this whenever a result is claimed to be reproducible.
---

# cross-run-determinism

1. Run the script twice and save both outputs.
2. Compare them with `diff` or a hash.
3. If they differ, grep for random, time and iteration over sets.
4. Fix seeds in a scratch copy and rerun to see which source caused the difference.

Parents: reproduce-before-rejudge (rerun original) x time-semantics-contract (clock use) x VERIFY

Status: Method only: not yet tested on this project.
