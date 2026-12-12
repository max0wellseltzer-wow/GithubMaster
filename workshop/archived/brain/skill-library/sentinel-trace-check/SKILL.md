---
name: sentinel-trace-check
description: Plant a distinctive marker value in an input and grep every output to see where it flows or vanishes. Use this whenever a claim says a field, flag or value is carried through a pipeline untouched.
---

# sentinel-trace-check

1. Choose a marker such as MARK_7c41d9e2 and put it in one field of a small input copy in the scratchpad.
2. Run the pipeline on the copy.
3. Run `grep -rn MARK_7c41d9e2` over the output folder and logs.
4. Report where it appeared, where it vanished and any place it was altered.

Parents: vacuous-success-audit (see whether a pass does real work) x fake-secret-sentinels (long distinctive marker string) x VERIFY

Status: Method only: not yet tested on this project.
