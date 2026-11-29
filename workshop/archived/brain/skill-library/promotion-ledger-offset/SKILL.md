---
name: promotion-ledger-offset
description: Use this whenever a test in tv-tests/tests.json was promoted and you need to see which real run paid for it, and which promotion has no offsetting entry in the skill-tools proof file.
---

# promotion-ledger-offset

1. Count promoted entries with `grep -c -i promot tv-tests/tests.json`, then read the proof tally with `tail -n 1 brain/library/skill-tools-proof/real_runs.txt`.
2. List failed runs with `grep -n -i fail brain/library/skill-tools-proof/real_runs.txt | head -n 10`.
3. For each promoted name, grep real_runs.txt for it. No hit means an unpaid debit.
4. Report debits, credits and unpaid names as three counts. Edit nothing.

Born from: promotion-tax. Lens: Double-entry bookkeeping. Parents: promoted-decision-test-cost, tests-json-registrar.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
