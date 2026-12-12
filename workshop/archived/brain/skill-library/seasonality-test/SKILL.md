---
name: seasonality-test
description: Test calendar effects honestly - group returns by weekday, month, day of month, turn of month, hour or a custom bucket; a between-bucket F test with a permutation p-value; each bucket vs the rest (Welch t) with false-discovery-rate control across buckets; and a split-half stability check of the bucket ranking - so a "Monday effect" found by slicing data has to survive more than one slice. Use this whenever Max asks about a day-of-week, month-of-year, turn-of-month, time-of-day, holiday or expiry-week effect, "is crypto weaker on weekends?", "does this work better in January?", or sees one calendar bucket that looks special (paper-only research). Pairs with fdr-control, regime-split, signal-nulls, deflated-sharpe and bootstrap-ci.
---

# seasonality-test

Slice any return series into 12 months or 31 days and some slice will look remarkable. Usually it means nothing. This tool asks three questions in order: do the buckets differ at all (permutation F test)? Which bucket differs, after correcting for testing all of them (BH)? Does the pattern show up in both halves of history? A genuine effect should pass all three.

## The tool (ships with this skill)

`seasonality.py` - pure stdlib, selftest 7/7:

```
from seasonality import seasonality, BUCKETS
rep = seasonality(dates, returns, bucket="weekday", perms=500, q=0.10, min_n=20)
rep["f_p"], rep["buckets"], rep["half_rank_corr"], rep["too_small"]
python seasonality.py --selftest
# planted Monday -0.25sd: F p 0.003, Monday t -6.8; pure noise: F test rejects 3/40 datasets, FDR flags 3/40
```

- `bucket` is one of weekday, month, day_of_month, turn_of_month or hour (needs datetimes), or any function from a date to a label.
- `perms` sets the permutation p-value floor at 1/(perms + 1), so use 500 or more to show p < 0.01.
- Buckets with fewer than `min_n` observations are listed in `too_small` and left out of every test.

## Uses and limits

Run it before believing any calendar pattern, and count the bucketings you tried: testing weekday, month and day-of-month is three looks, so tighten q or use `fdr-control` across them. With two buckets (e.g. turn-of-month vs rest) both share one p-value, so read the means to see which side is higher. The permutation test assumes returns are exchangeable. Volatility clustering makes that approximate, so cross-check with `regime-split`. A real effect can still be too small to trade after costs (`market-impact`). Paper-only.
