---
name: market-impact
description: Price what a trade really costs - half-spread + fees + square-root-law market impact (impact ~ y * daily vol * sqrt(order size / daily volume)) - then net it against a strategy's gross edge and solve for capacity, the order size where costs eat the whole edge. Use this whenever Max has a backtest that ignores costs, asks "does this survive trading costs?", "how much money can this strategy run?", sizes an order against volume, compares a thin edge to the spread, or sees a high-turnover or small-cap / illiquid result that looks too good (paper-only research). Pairs with kelly-sizing, vol-targeting, drawdown-stats, deflated-sharpe and triple-barrier.
---

# market-impact

Most backtests that die in practice die on costs. A trade pays half the spread, the fees, and market impact: your own order moves the price against you. Impact isn't linear. It grows roughly with the **square root** of how much of the day's volume you take, which is why a strategy that works at $10k can lose money at $1M. This tool prices the round trip and tells you where the edge runs out.

## The tool (ships with this skill)

`market_impact.py` - pure stdlib, selftest 8/8:

```
from market_impact import impact_bps, one_way_bps, round_trip_bps, net_edge_bps, capacity
one_way_bps(size=50_000, adv=5_000_000, sigma_bps=200, spread_bps=4, fee_bps=1)
net_edge_bps(gross_edge_bps=30, size=50_000, adv=5_000_000, sigma_bps=200, spread_bps=4, fee_bps=1)
capacity(gross_edge_bps=30, adv=5_000_000, sigma_bps=200, spread_bps=4, fee_bps=1)
python market_impact.py --selftest
# $50k into $5M ADV, 2% daily vol, 4bp spread, 1bp fee -> 19.00 bps one way; capacity at a 30bp edge = $28,125
```

- `size` and `adv` use the same units. `sigma_bps` is DAILY volatility in bps (2% = 200). `y` (default 0.8) is the impact coefficient; the published range is about 0.5-1, so re-run at both ends.
- `capacity` returns 0 when spread plus fees alone already exceed the edge. No size makes such a strategy work.

## Uses and limits

Charge every backtest trade a round trip from this before you believe its Sharpe. Re-run `deflated-sharpe` on the net returns, not the gross ones. The square-root law is an empirical average for orders worked over the day. It says nothing about a single large print, a halted or gapping market, or crypto venues with thin books. It models temporary impact only, not permanent drift or adverse selection. Treat capacity as an upper bound and stay well below it. Paper-only.

## size_for_cost (inverse, added 2026-10-16)

`impact_bps` run backwards: instead of "what does this order cost?", "how big can the order be before it costs more than I can spend?". Use it to size a child order or a rebalance leg to a cost budget rather than discovering the cost afterwards.

```
from market_impact import size_for_cost
size_for_cost(cost_budget_bps=12, adv=5_000_000, sigma_bps=200, y=0.8)   # -> 28,125 (0.56% of ADV)
```

Same parameters as `impact_bps`, closed-form inverse of the square-root law: `size = adv * (budget / (y * sigma))^2`. It budgets IMPACT only; to budget the whole one-way cost, pass `budget - spread/2 - fee` (a negative remainder means no size fits). `capacity` answers the round-trip version against a gross edge. The selftest plugs the answer back into `impact_bps` and checks that 1% more size breaks the budget.
