---
name: fail-first-decode
description: Before celebrating a pass, decode every failure and error line in the output. Use this whenever a run finishes with a few errors among many passes.
---

# fail-first-decode

1. Capture the full output to a scratch file and grep it for `FAIL|ERROR|Traceback|skipped`.
2. For each hit, write a one-line cause, found by reading the line and its test.
3. Decide whether the cause is the code, the test or the environment.
4. Report failures first in the reply and the passes after them.

Parents: rootmend (reproduce the failure) x vacuous-success-audit (check a pass is not empty) x HONESTY

Status: Method only: not yet tested on this project.
