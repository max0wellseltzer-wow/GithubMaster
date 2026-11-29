---
name: successor-outside-test-check
description: Shows the key shape of tv-screener/tests.json and who last edited it, so a successor skill is judged only by tests it did not write. Use this whenever a skill is proposed to replace or certify another.
---

# successor-outside-test-check

1. Run `grep -o '^ \{1,4\}"[^"]*": ' tv-screener/tests.json | sort | uniq -c | sort -rn | head -n 10` to see the key shape across its 7821 lines.
2. Run `git log --format='%h %an %ad %s' --date=short -- tv-screener/tests.json | head -n 10` to see who edited the tests and when.
3. Imagine being one test asked to vouch for a skill that wrote you. If the successor's commit also edits this file, mark the check as not outside. Report only.

Born from: outside. Lens: Synectics. Parents: plans-in-use-outlier-gate, tests-json-endpoint-audit.

Status: Method judged by two blind Sonnet judges (useful 2, 3; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
