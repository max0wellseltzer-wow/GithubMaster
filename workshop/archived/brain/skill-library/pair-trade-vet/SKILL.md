---
name: pair-trade-vet
description: Use this whenever Max has two price series and asks whether they make a pairs trade - are they cointegrated, does the spread mean-revert and how fast, and does the expected reversion beat the round-trip cost - and wants one verdict with reasons. Combines cointegration, adf-test, half-life and market-impact.
---

# pair-trade-vet

Two prices that move together are not necessarily a tradeable pair. The spread has to be stationary, it has to revert fast enough to hold, and one reversion has to pay for two legs of costs. `vet()` asks each question with the matching sibling tool and returns a verdict: **TRADEABLE-ON-PAPER**, **NOT COINTEGRATED** or **COSTS EAT IT**. It imports their code and copies none.

## The tool (ships with this skill)

`pair_vet.py` - stdlib plus the sibling tools `cointegration.py`, `adf.py`, `half_life.py` and `market_impact.py`, found relative to the file. Selftest 7/7.

```
from pair_vet import vet
r = vet(y, x, costs={"size": 50_000, "adv": 5e6, "sigma_bps": 150, "spread_bps": 4, "fee_bps": 1},
        entry_z=2.0, hold=None, lags=1)
r["verdict"], r["reasons"]
# also: hedge_ratio, eg_adf_t, eg_crit_5pct, spread_adf_t, half_life, spread_sd,
#       captured_fraction, expected_reversion_bps, round_trip_cost_bps, net_bps
python pair_vet.py --selftest
```

- **Cointegration**: Engle-Granger, with the residual ADF compared against the EG critical value. The plain ADF on the spread is reported as a second opinion, but EG's stricter bar decides.
- **Reversion**: an entry at `entry_z` spread standard deviations reverts by `1 - decay_weight(hold, half_life)` within `hold` bars (default 3 half-lives, about 88%). This is in bps of gross notional, `mean|y| + |b| * mean|x|`.
- **Cost**: `round_trip_bps(**costs)` from market-impact (half-spread + fee + square-root impact, twice). Both legs are assumed to pay the same bps.

## Uses and limits

Paper-only research: TRADEABLE-ON-PAPER is a reason to forward-test the pair (see forward-pipeline), never a reason to trade it. Limits:
- Everything is in-sample. A cointegrating relationship can break, so re-vet it on a holdout window.
- Testing many pairs and keeping the best is multiple testing. Correct the selection with fdr-control.
- The reversion model is an exponential decay with the fitted half-life. It ignores stop-losses, regime breaks, borrow costs and funding.
- Prices should be positive levels on the same clock. Log prices work too, but then the bps conversion is only approximate.
