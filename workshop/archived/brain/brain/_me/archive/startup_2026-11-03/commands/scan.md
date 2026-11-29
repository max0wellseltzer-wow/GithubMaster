---
description: Run Max's stocks scan - a backtest of a condition, or today's firings
argument-hint: [today N | backtest] [extra stock_scan.py flags]
---
Use the `test-a-condition` skill. Run, through `tools/receipt.py` so the numbers get an id:
- `today N` -> `python -I experiments/stock_scan.py --today N --no-etf --min-price 5 --min-dollar-volume 1e6`
- `backtest` (or nothing) -> `python -I experiments/stock_scan.py --no-etf --min-price 5 --min-dollar-volume 1e6`
adding any flags in "$ARGUMENTS". Report the result in plain words with the receipt id, the baseline beside it and
the charged p; then run the `numbers-auditor` agent on your draft before sending. If the stock download is still
running, say how many stocks were available (the scan only sees files on disk).
