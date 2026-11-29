---
name: failures-softer-set-queue
description: Splits data/stocks/FAILURES.txt into softer failures and hard 404s and prints the softer symbols as a queue for the next worker. Use this whenever you need to keep the softest of work in the same file.
---

# failures-softer-set-queue

1. Tally reasons with `cut -f3 data/stocks/FAILURES.txt | sort | uniq -c | sort -rn`.
2. Treat every reason other than HTTP Error 404 as the softer set, and print its symbols with `awk -F'\t' '$3 !~ /404/ {print $1}' data/stocks/FAILURES.txt | head -20`.
3. Propose, as text for Max, a one-line note per softer reason that a later worker could read first.
4. Never write to the file.

Born from: wish. Lens: Stigmergy. Parents: checked-only-symbol-accounting, caste-split.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 0, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
