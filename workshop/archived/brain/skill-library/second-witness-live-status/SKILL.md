---
name: second-witness-live-status
description: Recomputes the numeric claims in LIVE_DATA_STATUS.md from the raw downloads, treating the file like a witness statement whose cargo is inspected at the dock. Use this whenever another instance's status note is about to be believed.
---

# second-witness-live-status

1. List every figure the note asserts with `grep -n -E "[0-9]{3,}" LIVE_DATA_STATUS.md | head -40`.
2. For each figure, recount from research_notes/raw_2026-10-19/ with ls and wc -l, blind to the note's own number.
3. Label each claim matches, differs or uncheckable, and record that the file is dated 2026-10-21.
4. Report the table only. Do not edit the status file or the raw folder.

Born from: operation. Lens: Synectics. Parents: recent-writes, backup-witness.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
