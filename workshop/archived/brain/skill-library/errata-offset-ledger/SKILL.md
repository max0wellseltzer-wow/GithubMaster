---
name: errata-offset-ledger
description: Use this whenever brain/ideas/2026-10-31_open-tasks.md claims a gain, to find its offsetting entry in tv-guard/errata.md using ids and counts only.
---

# errata-offset-ledger

1. Banned: a prose summary matching tasks to errata. The cage is output of ids and counts, never task text.
2. Count task lines citing an errata id with `grep -c -w 'E[0-9][0-9]*' brain/ideas/2026-10-31_open-tasks.md`.
3. List errata ids with `grep -o '^- E[0-9]*' tv-guard/errata.md`.
4. Report two numbers, gains claimed and gains with an offset. Edit nothing.

Born from: cagewright. Lens: Double-entry bookkeeping. Parents: payback-claim-ids, quit-test-restatement-count.

Status: Method judged by two blind Sonnet judges (useful 2, 1; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
