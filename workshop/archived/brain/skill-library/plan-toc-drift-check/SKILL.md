---
name: plan-toc-drift-check
description: Compares plans/PLAN_TOC.md with the headings in plans/PLAN.md. Use this whenever a section is cited from the table of contents and may have moved.
---

# plan-toc-drift-check

1. Grep headings with grep -n of GT cards and section marks in plans/PLAN.md.
2. Compare the line numbers or titles with plans/PLAN_TOC.md.
3. List TOC entries with no heading and headings with no entry.
4. Propose the fix as a separate file; leave the TOC untouched.

Parents: doc-truth (documented thing matches reality) x map-vs-territory (claims against measured) x P2 grep the corpus

Status: Method only: not yet tested on this project.
