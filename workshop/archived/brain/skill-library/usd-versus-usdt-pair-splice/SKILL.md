---
name: usd-versus-usdt-pair-splice
description: Checks whether a long Kraken price history silently joins a USD pair to a USDT pair and measures the jump at the seam. Use this whenever a pair's history spans years.
---

# usd-versus-usdt-pair-splice

1. Run `grep -nE "USDT|USD|XBT|csv|parquet" tv-screener/screener/kraken_ohlcvt.py` from the repo root. It prints how pair names map to cache files and quote currencies.
2. For one asset, list which quote currencies exist and their first and last timestamps.
3. Run changepoint on the log ratio of any overlapping period between the two quotes.
4. Print the size of the ratio shift and the date. Call it a depeg or a splice only after reading both ends.

Parents: crossmatch (nearest-time pairing within tolerance) x changepoint (single most likely shift) x HONESTY-fail-first

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
