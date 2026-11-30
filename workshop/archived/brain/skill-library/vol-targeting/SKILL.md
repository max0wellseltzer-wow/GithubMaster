---
name: vol-targeting
description: Scale a position so its realized volatility lands near a target (e.g. 10% annualized) using an EWMA or rolling vol estimate built ONLY from past bars (lagged one bar), with a leverage cap, warmup handling, a turnover report and a causality probe that catches same-bar look-ahead. Use this whenever Max wants to size a strategy by volatility, "risk-target" or "vol-normalize" a return stream, compare strategies at equal risk, de-lever in high-vol regimes, asks "how much should I hold so this runs at X% vol?", or when a backtest's vol scaling might be peeking at the current bar. Pairs with garch-vol, kelly-sizing, risk-parity, drawdown-stats, hmm-regimes and walk-forward-split.
---

# vol-targeting

Volatility clusters: calm stretches and wild stretches each tend to persist. Volatility targeting holds more in calm stretches and less in wild ones, so the scaled series runs at roughly constant risk. The usual way to get it wrong is look-ahead. If the vol estimate for bar t includes bar t's own return, big moves shrink their own weight, and the backtest looks smoother than anything you could actually trade. This tool estimates vol only from bars before t. It also ships a probe that bumps bar t's return and checks that the weight for bar t stays the same.

## The tool (ships with this skill)

`vol_target.py` - pure stdlib, selftest 8/8:

```
from vol_target import vol_target, causality_probe, ewma_vol
res = vol_target(returns, target_ann=0.10, periods_per_year=252, method="ewma", lam=0.94, cap=3.0)
res["weights"], res["scaled"], res["report"]
# report: raw_ann_vol, scaled_ann_vol, mean/max_weight, share_at_cap, turnover_total/per_bar/ann
causality_probe(my_vol_fn, returns)   # False -> your estimator peeks at the same bar
python vol_target.py returns.txt --target 0.10 --ppy 252 --method rolling --window 20 --cap 2
python vol_target.py --selftest       # regime switch raw 0.234 -> scaled 0.106 (target 0.10)
```

- `method`: `ewma` (decay `lam`, seeded with the first `window` bars) or `rolling` (RMS of the last `window` bars). Bars before warmup get weight 0 and are left out of the stats.
- `cap`: the maximum leverage. `share_at_cap` tells you how often the cap binds. If it binds most of the time, the target is unreachable on this asset.

## Uses and limits

- This is paper-only research. Weights are computed on close-to-close returns, with no costs, slippage or financing charged. The turnover numbers are there so you can charge costs yourself.
- The vol estimate always lags. After a regime switch, the scaled series overshoots the target for a few bars. On the selftest's switching series, EWMA lands at 0.106 and rolling(20) at 0.109 against a 0.10 target. Expect error of that size, not an exact hit.
- The planted look-ahead version scored 0.1016, closer to the target than the honest one. A suspiciously perfect hit is a reason to run `causality_probe`, not a reason to celebrate.
- Volatility targeting changes risk, not edge. A zero-mean strategy stays zero-mean after scaling. Judge the result with drawdown-stats and bootstrap-ci, and choose `lam`/`window` inside walk-forward-split. Do not tune them on the full sample.
