---
name: promotion-bill-for-archived-branches
description: Use this whenever a branch archive is cited as proof that work was promoted and cleaned up; it shows what was deleted and who could have stopped it.
---

# promotion-bill-for-archived-branches

1. Run `grep -oE '"(tag_verified_live|branch_deleted|deleted_by)": [^,]+' receipts/2026-10-13_branch_archive.jsonl | sort | uniq -c` to count verified tags, deletions and actors across the 43 rows.
2. Read E5 in tv-guard/errata.md, where decide() crashed, and note whether the failing path halted or carried on.
3. Report each deletion lacking a live tag as an unpaid cost, and name who could have stopped it.

Born from: promotion-tax. Lens: Andon cord. Parents: mindpack-promotion-bill, archive-without-bloat.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
