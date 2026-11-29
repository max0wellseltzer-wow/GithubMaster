---
name: sequence-oracle-regimes
description: Banks the regime label sequence a model produces and compares it with outside data. Use this whenever a model labels regimes and claims they match the world.
---

# sequence-oracle-regimes

1. Save the label run lengths.
2. Compare changepoints with known market dates listed from a source.
3. Count matches against shuffled dates.
4. Report the match count and the null.

Parents: hmm-regimes (labels) x changepoint (tipping points) x STEERING S6

Status: Method only: not yet tested on this project.
