---
name: archive-tag-viability-count
description: Use this whenever you want the strongest link between archived branches and tv-forward errata followed to one count, stopping at that count.
---

# archive-tag-viability-count

1. Run `grep -o '"tag_verified_live": [a-z]*' receipts/2026-10-13_branch_archive.jsonl | sort | uniq -c` to count verified and unverified tags, as a seed bank checks viability.
2. Run `grep -c '"repo": "tv-forward"' receipts/2026-10-13_branch_archive.jsonl` and `grep -c '^- E' tv-forward/errata.md`.
3. Stop after reporting these counts and do not chase other pulls.

Born from: bounded-fascination. Lens: Biomimicry. Parents: tag-archive-before-branch-delete, promotion-bill-for-archived-branches.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
