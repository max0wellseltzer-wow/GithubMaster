---
name: quit-test-restatement-count
description: Restates the axis ledger quit test in several wordings and counts which entries answer each, beside the tv-guard errata count. Use this whenever a run is reported as a verdict.
---

# quit-test-restatement-count

1. Count key terms with `grep -o -i -E "verdict|invalid|quit" brain/ideas/2026-10-31_axis-ledger.md | awk '{print tolower($0)}' | sort | uniq -c`.
2. Write the quit test three different ways and check each ledger entry against all three.
3. Count errata with `grep -c "^- E" tv-guard/errata.md` and sort entries as goal work or method work.
4. Flag entries, like the 11-02 INVALID run, that fit only one wording.

Born from: goal-drift. Lens: Shannon's restatement. Parents: quit-test-for-context-threads, shared-ground-errata-census.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
