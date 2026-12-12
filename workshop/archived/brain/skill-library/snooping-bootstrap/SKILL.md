---
name: snooping-bootstrap
description: Test whether the best of many strategies beats a benchmark after accounting for the whole search, with a bootstrap over all of them. Use when strategies share data and correlated tries make simple Holm too harsh.
---

# snooping-bootstrap

1. Keep each strategy's excess return series.
2. Resample blocks of time jointly across strategies, preserving their correlation.
3. Compare the best observed mean with the distribution of the best resampled, recentered mean.

Parents: White's Reality Check (2000, from memory, not from this session's search; check before citing) x tv-tests harness

Status: Method only: not yet tested on this project.
