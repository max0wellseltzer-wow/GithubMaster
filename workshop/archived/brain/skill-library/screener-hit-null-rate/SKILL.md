---
name: screener-hit-null-rate
description: Measures how often a screener condition would hit on shuffled data. Use this whenever a screen is claimed to select outperformers.
---

# screener-hit-null-rate

1. Run the condition on the real universe and record hit count and forward return.
2. Shuffle returns across symbols within date many times, seeded.
3. Compare the real hit return against the shuffle distribution.
4. Report the p-value with the number of conditions tried.

Parents: signal-nulls (HAC and multiplicity) x list-position-bias (is selection really positional) x VERIFY

Status: Method only: not yet tested on this project.
