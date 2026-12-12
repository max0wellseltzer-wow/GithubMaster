---
name: liquidity-break-study
description: Scales order size up until a strategy's edge disappears and studies the shape of the break. Use this whenever a backtest assumes fills at the quoted price at any size.
---

# liquidity-break-study

1. Rerun with order size multiplied by 1, 2, 5, 10 and 50 under an impact model, naming the model's validity domain.
2. Find the size where net edge hits zero.
3. Read `tv-exec/limits.toml` and state whether that size is above or below the signed per-order ceiling.
4. Report which trades break first and what they share.

Parents: almgren-chriss (cost grows with size) x limit-headroom (Max's size ceilings) x STEERING S3

Status: Method only: not yet tested on this project.
