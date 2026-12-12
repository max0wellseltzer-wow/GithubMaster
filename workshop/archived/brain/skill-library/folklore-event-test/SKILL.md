---
name: folklore-event-test
description: Test a market folklore claim (CME gap fills, funding-hour moves) by its hit rate at event times against matched random non-event times with a permutation p-value, paper-only research. Use this whenever Max cites trader folklore or wants a rule checked at its trigger times. Pairs with signal-nulls and event-time.
---

# folklore-event-test

Mined evidence: venture V19 in memory `autotrade-ventures.md` is "Pre-registered tests of trading folklore, sold as articles (CME gaps, max pain, funding-hour)". Folklore usually survives because nobody asks the base rate: how often does the same thing happen at a random time?

## The tool (ships with this skill)

`folklore_test.py` - pure stdlib, selftest 6/6. It imports `timeframe-ladder`'s Binance loader.

```
from folklore_test import event_test, cme_gap_rule, funding_hour_rule
event_test(times, bars, event_times, outcome, covariate=None, bins=5, n_perm=2000)
python folklore_test.py --binance C:/Autotrade/data/binance/BTCUSDT/1h --rule cme-gap --since 2018-01-01 --until 2026-01-01
python folklore_test.py --binance ... --rule funding-hour --since 2020-01-01
python folklore_test.py --selftest
```

How the test works:
- **Outcome.** `outcome(bars, i)` returns True, False or None (not applicable).
- **Controls.** Every non-event bar with a defined outcome, optionally stratified into covariate quantile bins.
- **Null.** n_perm draws of one matched control per event give the null hit rate. The tool reports a one-sided and a two-sided p.
- **Why the matching matters.** The selftest plants a size confound: hits depend only on gap size and the events are all big. Unmatched, the test "finds" an effect (p 0.002). Matched, it does not (p 0.11).

Built-in rules (fixed UTC proxies; CME's hours move with US daylight saving):
- `cme-gap`: the event is the Sunday 23:00 bar, the anchor is the Friday 20:00 close, gap ≥ 0.2%, and "filled" means price trades back through the anchor within 168 bars. The covariate is the gap size.
- `funding-hour`: the event is an 00/08/16 UTC bar; the outcome is |return| above the median.

Real runs (2026-10-16) on BTCUSDT 1h:
- **CME gap fill, 2018-2025:** 365 gaps fill within a week 75.3% of the time. Random 50 h "gaps" of the same size fill 74.0%. Permutation p = 0.28: **the folklore is not supported**. Gaps fill because most price levels get revisited.
- **Funding hours, 2020 on:** 54.1% of funding-hour bars are big movers against 49.5% for other hours, p = 0.0005. But 00 UTC is also the daily open, so this is not yet evidence about funding. Hour-of-day volatility is the obvious rival. Next step: match on hour-of-day volatility, or compare 08/16 UTC alone.

## Uses and limits

- Paper-only research.
- Pre-register the rule, window and threshold before running, or the p-value means nothing.
- Spot data stands in for CME futures prices. CME crypto went 24/7 in 2026, so pass `--until` to stay in the gap era.
- Controls overlap each other in time. The permutation preserves the hit rate's marginal distribution, not the serial dependence.
- About 30 s on 70k hourly bars (20k-control cap).
