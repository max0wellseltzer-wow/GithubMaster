---
name: Never Delete Branches
purpose: max-rules
when: Branch deletes: D157 (2026-10-13) - archive-tag first, verify sha, then delete; the MERGEPLAN 43 are done. Max's…
source: C:/Autotrade/claude_components/memory/never-delete-branches.md
---
---
name: never-delete-branches
description: "Branch deletes: D157 (2026-10-13) - archive-tag first, verify sha, then delete; the MERGE_PLAN 43 are done. Max's questions are not rulings (D78->D153 lesson)"
metadata:
  node_type: memory
  type: feedback
  originSessionId: d7d9593f-ea2e-41b8-ae4c-b3890931d8f4
  modified: 2026-10-13T21:24:18.186Z
---

Branch deletes are allowed only as archive-then-delete. Push the tag `archive/<branch>` at the exact head, check the
tag sha equals the branch sha, and only then delete. Never delete a branch outside a list Max approved.

**Why:** Max, 2026-10-12, asked "why would I want to delete old branches? they may hold clues." I recorded that as a
ban (D78(1)), and D153 corrected it to OPEN, because it was a question, not a ruling. On 2026-10-13 Max answered:
"archive them delete the 43 useless branches AFTER confering with the lead planning instances thru git hub" (to
pc-16effb71), and then "Yes, do it now" to me. D157 records it. The 43 branches of MERGE_PLAN section 4 were
archived and deleted; the receipt is receipts/2026-10-13_branch_archive.jsonl, and the script is
scratchpad archive_branches.py.
**How to apply:** for any further cleanup, ask Max with a named list and keep the archive-tag rule. Keep
claude/eager-cray-nof1xc, wip/eager-cray-nof1xc/plan-v3-raw and wip/pc-16effb71/pc-only-snapshot-2026-10-12. Never
merge d71/d72-lift (their tags exist only as a record). Record his questions as questions: [[question-not-ruling]].
Related: [[stop-means-stop-spending]] [[open-queue-pointer]]
