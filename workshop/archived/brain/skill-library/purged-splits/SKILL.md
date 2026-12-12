---
name: purged-splits
description: Print train and test ranges for walk-forward folds with overlap purged and an embargo gap. Use when setting up any time-series validation.
---

# purged-splits

`python -I -B scripts/splits.py BARS FOLDS HORIZON LOOKBACK [--anchored]`. Prints half-open bar ranges; no data needed.

Parents: purge-and-embargo x trap X8. Source: https://en.wikipedia.org/wiki/Purged_cross-validation

Status: Tool: its selftest passes; its usefulness here is not yet measured.
