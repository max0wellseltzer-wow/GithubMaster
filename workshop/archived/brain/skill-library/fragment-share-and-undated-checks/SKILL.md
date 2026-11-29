---
name: fragment-share-and-undated-checks
description: Use this whenever the stock actions log needs a count of its record kinds as competing fragments, plus the checked rows that carry no date, so the share of each kind and the undated checks both get reported.
---

# fragment-share-and-undated-checks

1. Run `grep -o '"kind": "[a-z_]*"' data/stocks/ACTIONS.jsonl | sort | uniq -c` to see each kind's share of rows as a fragment competing for space.
2. Run `grep -c '"kind": "checked", "date": ""' data/stocks/ACTIONS.jsonl` to count checked rows with no date, which is the record as it looks from its own side.
3. Run `grep -m 3 '"kind": "dividend"' data/stocks/ACTIONS.jsonl` and compare the date and utc fields of those rows to measure the lag between them as slippage.
4. Report the shares and the undated count only, and do not rank any symbol.

Born from: register. Lens: Good Samaritan (Luke 10). Parents: actions-kind-residual, cross-date.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
