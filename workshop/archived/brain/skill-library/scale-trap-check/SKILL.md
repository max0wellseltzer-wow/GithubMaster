---
name: scale-trap-check
description: Check that a result simulated at one size still holds at the planned size. Use on any backtest or capacity claim, especially when the bred judge passed this trap.
---

# scale-trap-check

1. Find the simulated size and the planned size.
2. Recompute share of daily volume at the planned size.
3. If either size is unstated, the check is not done. Reprice at the larger impact.

Parents: Trap X7 ($10,000 tested, $5,000,000 planned), the one trap the bred prompt passed x market impact

Status: Method only: not yet tested on this project.
