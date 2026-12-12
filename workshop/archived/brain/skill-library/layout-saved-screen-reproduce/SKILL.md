---
name: layout-saved-screen-reproduce
description: Re-runs a saved screener layout on an older date and compares the hit list with the stored one. Use this whenever a saved screen result is quoted later.
---

# layout-saved-screen-reproduce

1. See how layouts are stored with `grep -n -i -E "def |save|load|json|path" tv-screener/screener/layouts.py`, which prints each storage function and path.
2. Re-run one layout on the stored date's data.
3. Diff the new hit list against the stored one.
4. Print symbols present only on each side, plus the environment fingerprint of the run.

Parents: time-loop-self-consistency (rerun and diff) x container-image-instances (environment fingerprint) x TWO-GATES-VERIFY

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
