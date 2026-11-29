---
name: errata-class-census-cage
description: Counts how often each [CLASS] tag appears in tv-forge/errata.md and how many WORKLIST_2026-10-06.md lines name that class. Use this whenever a task's priority rests on a belief about which mistakes earned attention.
---

# errata-class-census-cage

1. The obvious skill matches each worklist task to an errata entry and calls it covered. Ban it; this skill never says a task is covered.
2. Run `grep -o '\[[A-Z_-]*\]' tv-forge/errata.md | sort | uniq -c | sort -rn | head -8` to get class counts.
3. For each class word, run grep -ci on WORKLIST_2026-10-06.md and print only the pair of counts.
4. Report classes with many errata and no worklist lines, and the reverse, as places where deserved attention and recorded mistakes disagree. Change nothing.

Born from: cagewright. Lens: Vineyard workers (Matthew 20). Parents: errata-class-counterparty, errata-entry-census.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
