---
name: purge-and-embargo
description: Split time-series data so test labels can't leak into training: remove overlapping samples and leave a gap. Use when validating anything with multi-bar horizons.
---

# purge-and-embargo

1. Write each sample's label window, from its start to the last bar it uses.
2. Purge training samples whose window overlaps a test window.
3. Embargo a gap after each test block, at least as long as the longest lookback or horizon.
4. Check lookbacks too: a 200-day indicator reaches back over a split.

Parents: Combinatorial purged cross-validation x trap X8. Source: https://en.wikipedia.org/wiki/Purged_cross-validation

Status: Method only: not yet tested on this project.
