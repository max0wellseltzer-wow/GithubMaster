---
name: power-check
description: Say whether a sample could show an effect this size - years needed for a Sharpe, or trades needed for a mean per trade. Use before a test is run or when a result is called underpowered.
---

# power-check

`python -I -B scripts/power.py sharpe ANNUAL_SHARPE YEARS` or `power.py trades MEAN STDEV N`. Uses t = 2 as the bar, a normal approximation.

Parents: Graveyard's UNDERPOWERED G2 replication x registered reports

Status: Tool: its selftest passes; its usefulness here is not yet measured.
