---
name: reverse-stress-test
description: Start from the disaster instead of the simulation - fix a max-drawdown or terminal loss of X over a horizon, block-bootstrap many paths from a return series, keep the ones that reach it and describe them (probability, which regimes or stretches of history they over-sample, mean path shape, how fast the loss arrives), with an importance-sampled estimate (block starts tilted toward losses, likelihood-ratio weights) so rare disasters still get enough paths. Use this whenever Max asks what would have to happen to lose X, how a strategy blows up, which regime a large drawdown is made of, or how likely a rare large loss is. Pairs with monte-carlo-paths, drawdown-stats, position-sizer, evt-tail and regime-split.
---

# reverse-stress-test

This reverses **monte-carlo-paths**. monte-carlo-paths simulates futures and reads off the losses. reverse-stress-test starts from the loss you fear ("down 30% at some point this year") and works backwards to the most likely way it happens.

## The tool (ships with this skill)

`reverse_stress.py` - pure stdlib plus monte-carlo-paths (sibling: `path_stats`, `percentile`, input checks), selftest 7 checks, about 5 s.

```
from reverse_stress import reverse_stress, is_probability
reverse_stress(returns, loss=0.30, kind="mdd", horizon=252, block=20, n_paths=4000)
is_probability(returns, loss=0.40, kind="terminal", horizon=126, block=10, n_paths=4000)
python reverse_stress.py returns.txt --loss 0.3 --kind mdd --horizon 252 --is
```

- **prob / hits**: the brute-force probability that a path reaches the disaster. `kind="mdd"` means a peak-to-trough drop of at least `loss` at any point. `kind="terminal"` means ending at least `loss` below the start.
- **regions**: the history is split into 10 stretches. `lift` is a stretch's share of the bars drawn into disaster paths divided by its share in all paths. A lift well above 1 shows which part of history the disaster is built from. In the selftest a planted crash regime has lift 2.2 and ranks top.
- **shape and speed**: mean equity at 10 checkpoints for disaster paths against all paths, and the 25th, 50th and 75th percentile of bars until the first breach.
- **is_probability**: block starts are drawn with probability proportional to exp(-theta x the block's log return), and each path is weighted by prod (1/n)/q(start). The estimate is unbiased for any theta. `theta=None` picks the smallest tilt from a short pilot that hits the disaster at least 20% of the time. It reports the effective sample size (`ess`) and a standard error. In the selftest it matched brute force on a 1.4% loss: 1.29% ± 0.04% against 1.39%.

The block draw is re-implemented here because the analysis needs each path's block starts, which `mc_paths.resample` does not return.

## Uses and limits

- A bootstrap can only rearrange history. A disaster made of moves the series never had has probability zero here. Use evt-tail for losses beyond the sample, and treat "the most likely scenario" as the most likely scenario built from this history.
- Blocks keep short-range clustering (choose `block` at least as long as a typical drawdown leg). Anything longer than a block, such as a regime lasting months, is cut apart and recombined.
- Paper-only research tool. It describes risk and gives no orders.
