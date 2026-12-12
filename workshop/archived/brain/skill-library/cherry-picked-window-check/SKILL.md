---
name: cherry-picked-window-check
description: Test whether a pattern depends on a particular range of the data by sweeping the start and end. Use this whenever a pattern is reported on a specific interval.
---

# cherry-picked-window-check

1. Compute the statistic on the reported range.
2. Sweep start and end across the data and print the statistic.
3. Find the range where the sign or size changes.
4. Report the fraction of ranges that support the claim.

Parents: aperture-sweep (sweep a window size and find flips) x cumulative-view (find the shortest window holding a total) x S1 hunt the mismatch

Status: Method only: not yet tested on this project.
