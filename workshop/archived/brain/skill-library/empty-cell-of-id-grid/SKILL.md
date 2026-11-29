---
name: empty-cell-of-id-grid
description: Use this whenever the payback audit needs its item ids laid out as a grid of id letters against outcomes like removed or kept, to find which combination no item occupies and propose it as a candidate, changing nothing.
---

# empty-cell-of-id-grid

1. Run `grep -o -E '\b[A-Z][0-9]{2}\b' brain/ideas/2026-11-01_payback-audit.md | sort | uniq -c` to list each id, such as B06 or G16, with its count.
2. Run `grep -n -i 'kind' brain/ideas/2026-11-01_payback-audit.md` to see whether any line defines a new kind.
3. Build the grid with id letters as rows and outcomes removed, kept, mutated, and added as columns. Mark a cell filled only if a line in the audit places an item there.
4. Report the first empty cell as a candidate method birth, stated as a question for Max, and write nothing to the audit.

Born from: operation. Lens: Zwicky box. Parents: payback-audit-tail-gap, audit-claim-recount.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 2, 2). Its commands ran, status EMPTY. Not yet shown to help on a real task.
