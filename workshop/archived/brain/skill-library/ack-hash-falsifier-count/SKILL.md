---
name: ack-hash-falsifier-count
description: Follows the pull between errata entries and branch acks to one count of hash-pinned lines and a test that would prove them stale. Use this whenever an ack line is trusted to hide a branch.
---

# ack-hash-falsifier-count

1. Claim: an ack hides a branch only while its head still matches. Run `grep -c -E '[0-9a-f]{7,40}' tv-guard/errata.md plans/silent_branches_ack.txt`.
2. For each pinned ack line, run git show -s --format=%h on its origin ref.
3. Any mismatch falsifies that line. Stop after this one pass.
4. Report pinned, matched and mismatched counts. Edit nothing.

Born from: bounded-fascination. Lens: Popper. Parents: silent-branch-niche-map, branch-followup-scan.

Status: Method judged by two blind Sonnet judges (useful 2, 3; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
