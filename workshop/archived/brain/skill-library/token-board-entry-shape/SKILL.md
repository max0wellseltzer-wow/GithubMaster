---
name: token-board-entry-shape
description: Use this whenever the token board gains entries, to check each hash-led line has the same shape and to list which owed items still lack a result.
---

# token-board-entry-shape

1. Run `grep -E "^- [0-9a-f]{8}," brain/ideas/2026-11-01_token-board.md | awk '{n++} /owed/{o++} END{print n+0" entries, "o+0" owed"}'` from the repo root.
2. For each owed line, check that it ends in a count such as 3/3 and a rig result, and list the lines that do not.
3. Report the list to Max in the board's own order. Do not edit the board.

Born from: borrowed. Lens: . Parents: button-store-owed-fields, token-board-reconcile.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
