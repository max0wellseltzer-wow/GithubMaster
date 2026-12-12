---
name: lipogram-route-search
description: Use this whenever the lawful live-chart route in tv-lens/progress.txt needs web research, forcing each search through an arbitrary writing rule before reading results.
---

# lipogram-route-search

1. Run `grep -o "D[0-9]\{2,3\}" tv-lens/progress.txt | sort -u | wc -l` to count recorded decisions, then read the D165 entry.
2. Pick one constraint, such as every query avoiding the words scrape and unofficial. Write about 5 queries under it.
3. Run one WebSearch per query, within roughly 14k hidden tokens in all, and keep only the URL and its terms-of-use sentence.
4. Report which route the rule forced that we would not have chosen. Change no file.

Born from: empty-job. Lens: Oulipo. Parents: crucible-note-reads-vs-progress, progress-date-hole.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
