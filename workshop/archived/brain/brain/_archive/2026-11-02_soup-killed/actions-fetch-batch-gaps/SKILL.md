---
name: actions-fetch-batch-gaps
description: Groups rows by their utc fetch stamp and finds symbols fetched in a different batch from their neighbours. Use this whenever freshness of corporate actions is claimed.
---

# actions-fetch-batch-gaps

1. Count rows per hourly utc batch, smallest first, with `grep -o '"utc": "[0-9-]*T[0-9][0-9]' data/stocks/ACTIONS.jsonl | sort | uniq -c | sort -n | head -n 10`.
2. Treat the batches with only a few rows as the thin ones.
3. For symbols in those batches, compare the newest action date with the batch hour.
4. Report mismatches as possibly delisted, not as errors.

Born from: round-one. Lens: pilot. Parents: actions-fetch-age, symbol-yahoo-rule-check.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 1, 1). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
