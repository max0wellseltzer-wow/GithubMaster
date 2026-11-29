---
name: handoff-sanction-gap
description: Use this whenever a brain/handoffs note passes work on, to list who acts, who checks, and what follows if a requested step is skipped.
---

# handoff-sanction-gap

1. Run `grep -n -iE 'Max|rate|paste|decide|next' brain/handoffs/2026-11-01_0256_db02b806.md | cut -c1-160`.
2. Label each hit's actor as Max, Claude or another AI.
3. Mark whether a check names an observable result. Test the surprise that the last line hands decisions to Max with no stated consequence.
4. Run `ls brain/handoffs | wc -l` to see how many handoffs exist.

Born from: birth-by-use. Lens: Ostrom. Parents: cold-handoff-check, handoff-board.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
