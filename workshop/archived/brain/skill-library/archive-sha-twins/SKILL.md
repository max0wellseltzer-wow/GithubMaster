---
name: archive-sha-twins
description: Use this whenever archive receipts are read, judging branches by shared commits instead of the verified flag, beside the failed ticker list.
---

# archive-sha-twins

1. Banned skill, counting tag_verified_live true.
2. Count shared commits with `grep -o '"head_sha": "[0-9a-f]*"' receipts/2026-10-13_branch_archive.jsonl | sort | uniq -d | wc -l`.
3. Two branch names on one commit are two names on one mailbox. List them.
4. Group data/stocks/FAILURES.txt reasons with `cut -f3 data/stocks/FAILURES.txt | sort | uniq -c | sort -rn`.

Born from: cagewright. Lens: Christ's parable form. Parents: archive-restore-web, card-build-receipt.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
