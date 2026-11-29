---
name: run-count-joint-check
description: Use this whenever a run record's closing tally needs checking against its body, with screener tests as the second claim.
---

# run-count-joint-check

1. Quote the last line of brain/library/skill-tools-proof/real_runs.txt, and one key line from `head -n 5 tv-screener/tests.json | cut -c1-100`.
2. Run `grep -c -i 'fail' brain/library/skill-tools-proof/real_runs.txt`; expect 2 plus the tally line.
3. A match keeps the claim (S2), a mismatch restricts it (S1). A null result is a full success.

Born from: crucible. Lens: Zhuangzi's skilled butcher. Parents: pen-run, finder-tries-counter.

Status: Method judged by two blind Sonnet judges (useful 2, 1; fascinating 0, 0). Its commands ran, status PASS. Not yet shown to help on a real task.
