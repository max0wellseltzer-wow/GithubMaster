---
name: errata-rerun-check
description: Use this whenever tv-lab/errata.md may be replayed or appended twice, to find duplicate lines and a silent assumption that WORKLIST_2026-10-06.md can verify.
---

# errata-rerun-check

1. Run `grep -v '^$' tv-lab/errata.md | sort | uniq -cd | sort -rn | head -10`.
2. Run `grep -n -i -E 'twice|again|retry|rerun' WORKLIST_2026-10-06.md | head`.
3. The re-pointed lines (15 of 15) assume line numbers stay put. Ask whether a second run shifts them.
4. Print evidence from both files. Change nothing.

Born from: counterweight. Lens: Idempotence. Parents: record-row-append, rerun-claim-crosscheck.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status EMPTY. Not yet shown to help on a real task.
