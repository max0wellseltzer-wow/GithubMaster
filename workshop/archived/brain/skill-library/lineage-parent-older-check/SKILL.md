---
name: lineage-parent-older-check
description: Verifies for each brain/_lineage.md entry that the named parent was committed before the child, the only evidence the file's claimed link can have in git. Use this whenever a lineage claim is used to justify reuse.
---

# lineage-parent-older-check

1. For each backticked path in C:/Autotrade/brain/_lineage.md (18 of them, all present on disk), find the first commit with `git -C C:/Autotrade log --diff-filter=A --format=%cs -- brain/<path> | tail -1`.
2. For each entry compare parent date to child date. Child older than parent contradicts the claim.
3. Seven of nine entries share 2026-10-27, so same-day ties will be common; list them as "same day, order unknown".
4. Report contradictions, ties and clean pairs. Existence of a path is not flow of ideas.

Born from: birth-by-use. Lens: pilot. Parents: lineage-from-commits, brain-context-claim-check.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 1, 2). Not yet run on real work.
