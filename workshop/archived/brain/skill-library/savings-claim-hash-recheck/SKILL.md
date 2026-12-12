---
name: savings-claim-hash-recheck
description: Use this whenever a dated number in brain/savings/savings.md is about to be trusted, to test it against the commit it names.
---

# savings-claim-hash-recheck

1. List dated claims and hashes with `grep -n -o '20[0-9-]* ([0-9a-f]\{8\})' brain/savings/savings.md`.
2. For each hash run git show -s --format=%cI with that hash. A missing commit means the claim has no independent anchor.
3. Compare commit date to note date and flag gaps over one day.
4. Say plainly that the oral-record idea works here only as this check. The sea-level part is analogy. Add what could be rebuilt from git alone if the folder vanished.

Born from: mechanism. Lens: Premeditatio malorum. Parents: decision-claims-recheck, savings-evidence-status.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
