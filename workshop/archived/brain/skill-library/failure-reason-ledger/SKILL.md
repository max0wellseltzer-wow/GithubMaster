---
name: failure-reason-ledger
description: Instead of a retry scheduler, partitions data/stocks/FAILURES.txt rows by reason so the parts sum to the row count. Use this whenever a ticker failure list is quoted next to shared/cadence.chain.jsonl.
---

# failure-reason-ledger

1. Tally reasons with `cut -f3 data/stocks/FAILURES.txt | sort | uniq -c | sort -rn`.
2. Add the counts and check they equal the file's line count, leaving no row uncounted.
3. List cadence names with `grep -o '"name":"[^"]*"' shared/cadence.chain.jsonl` and report whether any covers these failures. Propose no retries.

Born from: cagewright. Lens: Samkhya. Parents: block-then-retry-pairs, block-reason-census.

Status: Method judged by two blind Sonnet judges (useful 2, 1; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
