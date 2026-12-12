---
name: forward-backdating-hunt
description: Hunts for predictions that were logged after the outcome was knowable. Use this whenever a forward record looks better than its sample size suggests.
---

# forward-backdating-hunt

1. List logged predictions with their as-of time and write time under `tv-forward/data`.
2. Flag any whose write time is later than the bar it predicts.
3. Check the append path in `tv-forward/forward` for a gap between the check and the write.
4. Count flagged rows and print them before quoting any hit rate.

Parents: forward-score (anti-backdating at write time) x toctou-append-audit (append races) x HONESTY fail-first

Status: Method only: not yet tested on this project.
