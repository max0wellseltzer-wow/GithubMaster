---
name: errata-index-shape-first
description: Use this whenever tv-harvest/errata.md and plans/from_conversations/_index.csv are compared. The obvious skill, joining errata to sessions by text, is banned. The cage allows only column tallies.
---

# errata-index-shape-first

1. Tally relevance with `awk -F, 'NR>1 {print $6}' plans/from_conversations/_index.csv | sort | uniq -c | sort -rn`.
2. Tally dates in tv-harvest/errata.md with grep -o on a 2026 date pattern, then sort and uniq -c.
3. Write the one shape neither tally was asked about, such as a lone relevance value or a date gap.
4. No hypothesis until that note exists.

Born from: cagewright. Lens: Tukey. Parents: errata-single-removal-cage, rule-text-locator.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
