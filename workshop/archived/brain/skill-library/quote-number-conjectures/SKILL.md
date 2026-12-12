---
name: quote-number-conjectures
description: Use this whenever numbers in MAX_QUOTES.json might match numbers in the logs, to list candidate conjectures labeled unproven for Max to prove or drop.
---

# quote-number-conjectures

1. Before matching, note which number draws your eye first and why.
2. Run `grep -o -E "[0-9]+(\.[0-9]+)?" plans/MAX_QUOTES.json | sort | uniq -c | sort -rn | head -10` to print the most repeated numbers.
3. Search tv-core/progress.txt for each number with grep -c, and write one conjecture line per match.
4. Hand the list to Max as unproven. State nothing as fact.

Born from: outside. Lens: Muraqaba. Parents: claim-status-labels, gated-divergence.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
