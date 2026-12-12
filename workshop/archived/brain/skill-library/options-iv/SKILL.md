---
name: options-iv
description: Price European options with Black-Scholes-Merton (dividend/carry yield; q = r gives Black-76 on futures), compute the greeks (delta, gamma, vega, theta, rho), back out implied volatility with a safeguarded Newton-bisection solver that refuses prices outside no-arbitrage bounds, and check put-call parity on quotes. Use this whenever Max looks at options or prediction-market prices as probabilities, asks "what vol is the market pricing?", wants a fair value or greeks, compares implied vs realized vol (garch-vol), builds a volatility surface, or sanity-checks option quotes for stale or arbitrageable prices (paper-only research). Pairs with garch-vol, evt-tail, kelly-sizing, calibration-check and monte-carlo-paths.
---

# options-iv

An option price is a volatility forecast in disguise. Black-Scholes turns a volatility into a price, and implied volatility runs the formula backwards to read the market's forecast out of the price. This tool does both, plus the greeks. It refuses to invent a volatility for a price no model could produce.

## The tool (ships with this skill)

`options_bs.py` - pure stdlib, selftest 7/7:

```
from options_bs import price, greeks, implied_vol, parity_gap
price("call", S=100, K=100, T=1, r=0.05, sigma=0.2)       # 10.4506 (textbook)
greeks("put", 100, 95, 0.25, 0.04, 0.3, q=0.01)           # delta, gamma, vega, theta (per year), rho
implied_vol("call", 7.5, 100, 105, 0.5, 0.04)             # raises if the price breaks no-arbitrage bounds
parity_gap(call_px, put_px, S, K, T, r, q)                # ~0 for consistent quotes
python options_bs.py --selftest
# parity worst 1.8e-14; IV round-trip worst 1.7e-07 over 64 cases; greeks vs finite differences worst rel 1.8e-06
```

- T is in years and the rates are continuously compounded. vega is per 1.00 of volatility (divide by 100 for per vol point); theta is per year (divide by 365 for per day).
- A deep-in- or out-of-the-money option with near-zero vega carries almost no volatility information. Its implied vol is unstable even when the solver converges.

## Uses and limits

This is the European, constant-volatility model. American early exercise, discrete dividends, volatility smiles and jumps are outside it, which is why implied vol differs by strike. Use it to read and compare implied vols, not as proof that an option is mispriced. Before an implied-vs-realized comparison means anything, the realized-vol estimate has to cover the same horizon (`garch-vol`). Paper-only; no live orders.
