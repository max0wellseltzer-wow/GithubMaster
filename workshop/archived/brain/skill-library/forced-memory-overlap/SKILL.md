---
name: forced-memory-overlap
description: Pairs unmeasured IDEA rows in plans/CONTEXT_TECHNIQUES.md with error classes in tv-forward/errata.md. Use this whenever asking which memory must carry a step.
---

# forced-memory-overlap

1. Count unmeasured rows with `grep -c 'IDEA' plans/CONTEXT_TECHNIQUES.md`.
2. Count error classes with `grep -oE '\[[A-Z-]+\]' tv-forward/errata.md | sort | uniq -c`.
3. Invert by listing classes no technique row names. Stretch by saying which party re-reads the errata after an instance cycle.
4. Overlap both lists in one table. Research only, no edits.

Born from: market-fire. Lens: Bach's inventio. Parents: fire-idea-rows-and-visible-repairs, reverse-the-idea-rows.

Status: Method judged by two blind Sonnet judges (useful 2, 1; fascinating 2, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
