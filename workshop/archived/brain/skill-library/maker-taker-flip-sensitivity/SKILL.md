---
name: maker-taker-flip-sensitivity
description: Re-prices a strategy as if passive orders filled only some of the time, switching the rest to taker fees. Use this whenever a backtest assumes maker fills.
---

# maker-taker-flip-sensitivity

1. Define fill probabilities of 100, 70 and 40 percent for passive orders, and run `grep -rn -i -E "maker|taker|spread" tv-exec --include=*.py --include=*.toml` to find the fee and spread inputs the backtest already assumes.
2. Charge taker cost plus spread on the unfilled share.
3. Recompute net return for each probability.
4. Report the probability at which the sign flips; keep the claim at the weakest input's grade.

Parents: model-confidence-set (set of models not worse) x bid-ask-trade (spread charged) x GRADES-derived-claim-inherits-weakest

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
