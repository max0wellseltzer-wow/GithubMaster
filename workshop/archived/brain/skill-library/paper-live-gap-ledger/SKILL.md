---
name: paper-live-gap-ledger
description: Breaks the gap between paper and live results into causes by matching decisions. Use this whenever a paper strategy is compared with shadow or live fills.
---

# paper-live-gap-ledger

1. Take the two tv-exec audit chains and match rows on decision_id.
2. Tabulate unmatched rows on each side.
3. For matched rows split the gap into price, timing and size.
4. Print the residual left unexplained and do not call it noise.

Parents: paper-live-drift (match by decision id) x convolve-signals (two feeds of one quantity) x VERIFY

Status: Method only: not yet tested on this project.
