---
name: position-sizer
description: Use this whenever Max asks "how big should this position be?", sizes a strategy or backtest leg from its return history, wants one number that respects vol target, edge and tail risk at once, or asks which risk limit is actually binding (paper-only research). Combines vol-targeting, kelly-sizing and evt-tail into one call with a hard leverage cap.
---

# position-sizer

Each sizing rule on its own misses something. Vol targeting ignores whether there is any edge. Kelly ignores fat tails. A tail budget on its own ignores the vol target. This skill computes all of them and takes the smallest, then tells you which one bound. It imports the sibling skills' tools and does not copy their code.

## The tool (ships with this skill)

`sizer.py` - stdlib plus the sibling tools `vol_target.py`, `kelly.py` and `evt_tail.py`, found relative to the file. Selftest 8/8.

```
from sizer import size_position
r = size_position(returns, target_ann=0.10, ppy=252, kelly_fraction=0.5,
                  max_loss=0.02, es_q=0.99, lev_cap=2.0, method="ewma")
r["size"], r["binding"], r["candidates"]   # {"vol","kelly","tail","leverage"}
r["stats"]                                 # mean, sd, tail_xi, es, sized_es, ...
python sizer.py --selftest
python sizer.py returns.txt --target 0.10 --max-loss 0.02 --lev-cap 2
```

- `vol`: the causal next-bar weight, target / sigma, where sigma comes only from past returns (`vol_target`).
- `kelly`: fractional Kelly, mu/sigma^2 x fraction. It is 0 when the mean is at or below zero.
- `tail`: max_loss / ES_q, where ES_q is the expected shortfall from a peaks-over-threshold GPD fit (`evt_tail.pot`). `max_loss` is a per-bar budget expressed as a fraction of capital.
- `leverage`: the hard cap.

Selftest receipt: two series with the same 1% daily vol. The normal one gets size 0.626, bound by vol, with ES99 = 0.0271. The planted Student-t(3) one gets 0.565, bound by the tail cap, with ES99 = 0.0354.

## Uses and limits

Use it for a first sizing pass on a strategy or for a backtest's position weight. The binding constraint is often more useful than the number itself. Limits:
- Kelly comes from the sample mean, which is noisy. Keep the fraction at 0.5 or lower.
- The EVT fit needs at least 200 returns and, in practice, thousands before a 99% ES can be trusted. It assumes i.i.d. losses, so filter vol clusters with garch-vol first if conditional risk matters.
- The vol candidate reacts to the last ~20 bars when `method="ewma"`.
- One strategy at a time. There is no cross-asset correlation here (use risk-parity or cov-shrinkage for that).

Paper-only.

## size_from_ruin (inverse, added 2026-10-16)

Size backwards from the pain you can stand. Normally you pick a size and then read off the risk. Here you state the risk ("no worse than a 20% drawdown in a year, at most 5% of the time") and get the largest size that keeps to it:

```
from sizer import size_from_ruin
r = size_from_ruin(returns, max_drawdown=0.20, prob=0.05, horizon=252, n_paths=400, block=20)
r["size"], r["prob_at_size"], r["size_above"], r["prob_above"], r["binding"]
```

The paths are block-bootstrapped with monte-carlo-paths' `resample`. Every candidate size is scored on the same paths, and the size is found by bisection. `size_above` is the nearest size that breaks the limit, so you can see how sharp the edge is. The binding is `f_max` when even the cap (default 10x) stays inside the budget. The answer is only as good as the history it resamples: a crash the history never had cannot appear in any path. Use the smaller of this size and `size_position`. Paper-only.
