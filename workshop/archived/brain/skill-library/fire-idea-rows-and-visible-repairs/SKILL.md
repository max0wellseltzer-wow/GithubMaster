---
name: fire-idea-rows-and-visible-repairs
description: Use this whenever a context technique is adopted, to list which IDEA rows still lack a measurement and which errata repairs were appended in plain view.
---

# fire-idea-rows-and-visible-repairs

1. Count unmeasured rows and errata classes with `grep -c IDEA plans/CONTEXT_TECHNIQUES.md; grep -o '\[[A-Z-]*\]' tv-forward/errata.md | sort | uniq -c`.
2. Name who must act on each IDEA row, usually the successor instance, and quote that row.
3. Match each errata entry to the commit it cites, such as E5 and 729f6db.
4. Report repairs with no recorded commit as gaps. Change nothing.

Born from: market-fire. Lens: Kintsugi. Parents: reverse-the-idea-rows, backup-witness.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
