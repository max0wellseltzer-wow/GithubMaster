---
name: amihud-illiquidity-bucket
description: Computes per-stock Amihud illiquidity from daily files and shows how a scan's hit return changes across illiquidity buckets. Use this whenever small stocks dominate a result.
---

# amihud-illiquidity-bucket

1. Compute absolute return divided by dollar volume per day and take the median per stock.
2. Cut stocks into five buckets by this median.
3. Compute each bucket's mean scan return and number of hits.
4. State whether the top bucket carries the result and whether a trade of Max's size could clear there.

Parents: regime-split (conditional on a state) x fill-quality (cost versus mid) x STEERING-S1-hunt-the-mismatch

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.
