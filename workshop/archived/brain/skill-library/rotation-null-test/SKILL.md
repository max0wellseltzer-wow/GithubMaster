---
name: rotation-null-test
description: Test whether a signal's return beats chance by rotating it through time, which keeps its clustering. Use for a quick look at a 0/1 signal before a full harness run.
---

# rotation-null-test

`python -I -B scripts/rot.py FILE.csv SIGNAL_COL RETURN_COL`: uses every rotation. A quick look is not a result of record.

Parents: tv-tests' rotation null x block bootstrap. The harness stays the one door for real claims

Status: Tool: its selftest passes; its usefulness here is not yet measured.
