---
name: dividend-outlier-sweep
description: Finds absurd dividend values in data/stocks/ACTIONS.jsonl, such as 11,340,000,300,000 for TOPS on 2005-07-13, and counts how many rows and symbols are affected. Use this whenever you sum or average dividends from this file.
---

# dividend-outlier-sweep

1. Stream data/stocks/ACTIONS.jsonl (416,414 rows, 403,616 dividends) with python -I. Keep kind dividend. Never load the file whole.
2. Sort by value and print the top 20 with symbol and date, then the count above 1000 and above 100.
3. Do the same for split rows (8,755) against ratios outside 0.01 to 10.
4. Print affected symbols and what share of all dividend rows they are. Do not edit the file.

Born from: negative-space. Lens: pilot. Parents: declared-count, inventory-symbol-orphans.

Status: Method judged by two blind Sonnet judges (useful 3, 3; fascinating 2, 2). Not yet run on real work.
