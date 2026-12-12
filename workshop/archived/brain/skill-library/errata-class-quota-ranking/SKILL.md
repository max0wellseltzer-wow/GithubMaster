---
name: errata-class-quota-ranking
description: Use this whenever spare quota remains before the weekly reset and jobs need ranking by which errata mistake class they would stop.
---

# errata-class-quota-ranking

1. Run `grep -o '^- E[0-9]* \[[A-Z-]*\]' tv-lens/errata.md | awk '{print $3}' | sort | uniq -c | sort -rn` to count entries per class.
2. Work backward from each top class and name the check that would have caught its newest entry.
3. Rank candidate jobs by classes covered per unit of quota, and report the list without editing the file.

Born from: empty-job. Lens: Shannon's inversion. Parents: errata-class-counterparty, errata-class-census-cage.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
