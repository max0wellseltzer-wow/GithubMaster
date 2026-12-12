---
name: regime-break-study
description: Pushes a strategy into the regime it has not seen and studies how it fails. Use this whenever a strategy looks steady and its history may cover only one market state.
---

# regime-break-study

1. Fit regimes on the series with the hmm-regimes skill and mark each bar.
2. Report n, mean and drawdown per regime and the regime with fewest bars.
3. Replay the strategy only on the worst regime and on a block-shuffled version of it.
4. Describe the failure mechanism in one sentence, graded S2 with its decider named.

Parents: hmm-regimes (fit calm and turbulent states) x changepoint (locate the shift) x STEERING S3

Status: Method only: not yet tested on this project.
