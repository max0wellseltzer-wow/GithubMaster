---
name: ohlc-lint
description: Lint a price CSV for the defects that faked results here - duplicate dates, jumps like a split applied twice, impossible bars, wrong bar spacing, and a last bar that may still be forming. Use before backtesting a new file.
---

# ohlc-lint

`python -I -B scripts/lint.py FILE.csv [JUMP=5]`. Needs a date, time or timestamp column (ISO dates or epoch seconds) and high, low and close, in any case.

Parents: GRAVEYARD's data defects (ABVC, AAPL's 169 bars) x trap A6

Status: Tool: its selftest passes; its usefulness here is not yet measured.
