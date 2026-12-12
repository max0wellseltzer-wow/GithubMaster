---
name: freeze-frame
description: Takes the cross-section of a dated table as it was known at time t, dropping every row stamped or known after t, and reports what the frozen view hides relative to the full table. Use this whenever Max backtests or reviews a decision and must see only what was knowable then. Pairs with pov-core, lag-audit, time-semantics-contract and walk-forward-split.
---

# freeze-frame

A **time** lens that stops the clock at t. The table is cut to what was knowable at that moment:
- rows stamped after t are FUTURE;
- rows stamped on or before t but known only after t (a `known_at`, `published`, `revised` or `settled` column) are LOOK-AHEAD leaks, the classic backtest bug.

The lens then shows what hindsight changes: each numeric column's mean frozen against full, and each entity's last value as of t against its final value. With no time column, row order is the clock.

## The tool (ships with this skill)

`freeze_frame.py` - pure stdlib on pov-core, selftest 8/8. Reads `table` (CSV) and `items` (JSON list of dicts).

```
python freeze_frame.py rows.csv --opt t=2026-10-01
python freeze_frame.py --selftest
```
Example: `LOOK-AHEAD row 1: stamped 2026-10-02 but known only at 2026-10-05 - invisible at t`

## Uses and limits

- Use it on settlement tables, forward-record rows and any dataset with revisions (TradingView revises recent bars).
- Without a known-at column, leaks cannot be seen, and the summary says so.
- A t before anything was known is reported, not refused: `0/N rows visible, F future, L look-ahead leak(s)`, with every entity NOT YET VISIBLE (fixed after the 2026-10-24 survey, which saw a ValueError there).
- Times compare as ISO text or numbers. Mixed formats such as `10/09/2026` compare wrongly.
- Paper-only. It slices the data and does not judge a strategy.
