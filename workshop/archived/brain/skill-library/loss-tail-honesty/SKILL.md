---
name: loss-tail-honesty
description: Estimates how fat a strategy's loss tail is and whether it gains or loses from volatility. Use this whenever a strategy is described as safe or low risk.
---

# loss-tail-honesty

1. Fit the tail index and an extreme loss estimate.
2. Compute the Jensen gap of the payoff against a volatility shift.
3. Print both with intervals.
4. Name the instrument validity domain, for example the daily horizon only.

Parents: evt-tail (Hill and POT) x antifragile (Jensen gap) x VERIFY

Status: Method only: not yet tested on this project.
