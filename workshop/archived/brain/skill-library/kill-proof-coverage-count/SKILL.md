---
name: kill-proof-coverage-count
description: Counts worklist lines that carry kill, null or fail wording against all list items. Use this whenever fifty tasks may promise a proof that could kill them but some lack one.
---

# kill-proof-coverage-count

1. Run `grep -c -i 'kill' WORKLIST_2026-10-06.md; grep -c -i 'null' WORKLIST_2026-10-06.md; grep -c -E '^(- |[0-9]+)' WORKLIST_2026-10-06.md`.
2. List items with no such wording via `grep -n -v -i 'kill\|null\|fail' WORKLIST_2026-10-06.md | head -30`.
3. Report where more tasks came at the cost of weaker proofs, and which gaps could be closed without adding lines.

Born from: birth-by-use. Lens: TRIZ. Parents: max-inbox, decision-menu.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
