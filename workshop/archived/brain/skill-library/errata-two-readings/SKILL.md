---
name: errata-two-readings
description: Use this whenever an errata entry reports a check that is clean in one shell and red in another, since both readings must be kept side by side instead of merged into a single pass or fail.
---

# errata-two-readings

1. Read tv-core/errata.md, an append-only file of 64 lines, newest last. Find lines recording a clean or red result.
2. Ask what each way of running the check sees that the other does not. Keep both readings as separate entries.
3. Run from the repo root: `grep -n -i -E "clean|red" tv-core/errata.md | head -20`
4. Count each state and list any check showing both results. Do not edit the errata file.

Born from: fascination. Lens: Two-Eyed Seeing (Mi'kmaw). Parents: blame-failure-by-branch, chain-fork-guard.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
