---
name: forward-spec-hash-verify
description: Verifies that a forward test's frozen spec still matches its registered hash. Use this whenever tv-forward predictions are about to be scored or cited.
---

# forward-spec-hash-verify

1. Find the registered spec in `tv-forward/config` and its recorded hash.
2. Recompute the hash of the current file with sha256 and compare.
3. Run `git log --oneline -- tv-forward/config` and check no edit post-dates the first logged prediction.
4. Report MATCH or MISMATCH with both hashes.

Parents: forward-pipeline (register frozen spec) x egg-lay (hashed spec, tamper shows) x TWO GATES

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.
