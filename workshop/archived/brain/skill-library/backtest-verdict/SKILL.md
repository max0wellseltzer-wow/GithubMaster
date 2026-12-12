---
name: backtest-verdict
description: One call from a backtest's gross per-period returns (plus costs and the Sharpes of EVERY trial in the search) to a single PROMOTE TO FORWARD / REJECT verdict with the failing reasons listed - net-of-cost Sharpe, deflated Sharpe/PSR, PBO, max drawdown and a bootstrap CI of the mean. Use this whenever Max finishes a backtest or parameter search, asks "is this strategy real?", "should we go forward with this?", "does it survive costs?", or picks a best config out of many. Combines market-impact, deflated-sharpe, pbo-overfit, drawdown-stats and bootstrap-ci.
---

# backtest-verdict

A backtest has several separate ways to fool you: costs eat the edge, the best of many trials looks good by luck, the in-sample winner falls apart out of sample, and the drawdown is too deep to hold. This skill runs all of those checks in one call by importing the five sibling tools. It doesn't copy their code. The result is one verdict. It never says "trade it": the best possible outcome is PROMOTE TO FORWARD, and the next step is `forward-score`.

## The tool (ships with this skill)

`verdict.py` - stdlib + sibling tools, seeded, selftest 7/7, about 1 s:

```
from verdict import verdict
verdict(gross, trial_sharpes, turnover=turn, cost_bps=10)                    # flat bps per unit turnover
verdict(gross, trial_sharpes, trade_sizes=q, adv=adv, sigma_bps=200, spread_bps=4, fee_bps=1)  # sqrt-law impact
verdict(gross, trial_sharpes, candidates=matrix)                             # rows=time, cols=configs -> PBO
python verdict.py --selftest
```

The tool returns `verdict`, `reasons`, `next_step`, `gross_sharpe`, `net_sharpe` (per period), `net_sharpe_ann`, `dsr`, `psr_vs_zero`, `sr0`, `pbo`, `max_drawdown`, `mean_ci` (a block bootstrap of the net mean) and `warnings`.
- **PROMOTE TO FORWARD** only if DSR >= 0.95, net Sharpe > 0, and PBO < 0.5 (PBO is checked only when you pass a candidate matrix). Anything else is **REJECT**, with every failing reason listed.
- `trial_sharpes` must be **per-period** Sharpes of **all** configurations tried, including the chosen one. If you leave trials out, DSR is overstated. If any trial is > 1.5, the tool warns that the values look annualized.
- DSR is computed on the **net** series, which is the conservative choice.

## Uses and limits

Paper-only research. A PROMOTE means "log it to forward-score and let unseen data decide". It is not a signal to trade. The verdict can only be as honest as its inputs: an incomplete trial list, look-ahead in the gross returns, or optimistic cost inputs will all inflate it. The mean CI is reported for context but doesn't gate the verdict. Max drawdown is reported for the same reason; judge it against what you could actually sit through.
