---
name: errata-flip-test
description: Use this whenever a compaction summary of tv-lab/errata.md needs a check that dropping a line would change a decision.
---

# errata-flip-test

1. Run `grep -oE "[0-9]+ of [0-9]+" tv-lab/errata.md | sort | uniq -c | sort -rn | head` to list the kill ratios that carry a testable claim.
2. Read C:\Autotrade\brain\ideas\2026-10-31_what-forgetting-costs.md for its flip criterion.
3. For each entry, write which decision flips if it is dropped, and report entries where none does.

Born from: wish. Lens: Turing's replacement. Parents: errata-old-decision-ids, summary-flip-cadence.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
