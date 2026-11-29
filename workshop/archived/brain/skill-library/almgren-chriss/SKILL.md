---
name: almgren-chriss
description: Compute the optimal way to work a large order over N periods (Almgren-Chriss 2000) - closed-form sinh trajectory with the discrete kappa, trade list, expected cost and variance, the E + lambda*Var objective, and the efficient frontier of cost vs risk over lambda - versus the straight-line TWAP. Use this whenever Max needs to liquidate or build a position too big to trade at once, asks "how fast should I sell?", "TWAP or front-load?", "what does urgency cost?", wants an execution schedule or cost-vs-risk trade-off, or sizes a backtest whose fills assume instant execution (paper-only research). Pairs with market-impact, vol-targeting, garch-vol, kelly-sizing and monte-carlo-paths.
---

# almgren-chriss

Selling fast moves the price against you (impact). Selling slowly leaves you holding risk while the price wanders. Almgren-Chriss puts a price on both and finds the schedule that minimises expected cost plus lambda times variance. With lambda = 0 you are risk-neutral and get TWAP, equal slices. As lambda grows, the schedule sells more up front. The frontier shows how much expected cost each unit of risk reduction costs.

## The tool (ships with this skill)

`almgren_chriss.py` - pure stdlib, selftest 7/7:

```
from almgren_chriss import schedule, cost_of, twap, frontier
s = schedule(X=1e6, N=10, sigma=0.95, eta=2.5e-6, gamma=2.5e-7, lam=1e-6)
s["holdings"], s["trades"], s["E"], s["V"], s["U"], s["kappa"], s["half_sold_by"]
cost_of(twap(1e6, 10), 1e6, 0.95, 2.5e-6, 2.5e-7, lam=1e-6)     # score any schedule
frontier(1e6, 10, 0.95, 2.5e-6, 2.5e-7, lams=[0, 1e-7, 1e-6, 1e-5])
python almgren_chriss.py --selftest
python almgren_chriss.py --X 1e6 --N 10 --sigma 0.95 --eta 2.5e-6 --gamma 2.5e-7 --lam 1e-6
# lam 1e-6: optimal U 1,205,779 vs TWAP 2,934,625; first slice 185k (lam 1e-7) vs 822k (lam 1e-5), TWAP 100k
```

- `eta` is temporary impact ($/share per unit trading rate) and `gamma` is permanent impact ($/share per share). `sigma` is price volatility in $/share per sqrt(period). `tau` is the period length (default 1). `eps` is a fixed half-spread per share.
- The model needs `eta_tilde = eta - gamma*tau/2 > 0`. Inputs that break this are rejected, as are N<1 and negative eta, gamma, sigma or lambda.
- `kappa` uses the discrete formula `cosh(kappa*tau) = 1 + lambda*sigma^2*tau^2 / (2*eta_tilde)`. `1/kappa` is the schedule's natural time scale. When it is much shorter than the horizon, the order is mostly done early.

## Uses and limits

Use it to choose an execution horizon and urgency, and to replace "filled at the close" in a backtest with a realistic cost and risk for large orders. The model is linear impact, arithmetic Brownian motion, constant volatility and a static schedule decided up front. Real impact is closer to square-root (`market-impact`), volatility clusters (`garch-vol`), and adaptive schedules can do better. The output is only as good as eta and gamma, which you have to estimate from your own fills, and published values are rough. Liquidation only: for a buy program, mirror the signs. Paper-only research.
