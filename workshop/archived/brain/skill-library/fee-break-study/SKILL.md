---
name: fee-break-study
description: Pushes a strategy's fee assumption upward until it stops working and studies where and why it breaks. Use this whenever a backtest has a cost number that nobody has stressed.
---

# fee-break-study

1. Rerun the strategy at fee multiples of 1, 2, 4, 8 and 16 with other inputs fixed.
2. Record the multiple where net return crosses zero and which trades flip sign first.
3. Compare that break to the realised cost from `tv-exec/data/audit.chain.jsonl` if any fills exist.
4. Report the break point as a finding about the strategy, not a pass or fail.

Parents: fill-quality (realised cost in basis points) x reverse-stress-test (start from the failure) x STEERING S3

Status: Method only: not yet tested on this project.
