# Lessons from the cost tests (2026-10-31, session b8ac0e3c)
Numbers and receipts: `../ideas/2026-10-31_lean-protocol.md`. List prices, 12,856 replies. A lesson here is not a rule.

- Prices: Opus 5.5 $4 input, $8 1 h write, $0.20 read, $20 output; Sonnet 5.5 half that; Fable 5.1 2.5x Opus, reads 1.25x.
  A cache read is 5% of input, not 10%. Receipts recompute exactly.
- Most of the bill: writes 45%, reads 24.5%, visible output 17%, thinking 13%. Prose is 6% of visible output by characters.
- A restart after /compact is about 71k; a note and /clear about 25k. With auto-compact off, hand off near 150-200k: it would have
  saved 8-12%, and never restarting would cost up to 54% more.
- Leaving a session idle over an hour re-bills all of it at the write price: 60 of those cost $58 extra.
- Bash heredocs with backslashes are blocked by the escape hook (133 times in 8 days): use Write.
- A third of Write text rewrites a path the session already wrote: Edit instead.
- Moving big results into subagents saves about nothing. Use subagents for parallel work or isolation.
- When you measure, read `modelUsage` in the receipt. One effort test here was invalid because the default model had changed.
- In Git Bash, `claude -p "/usage"` needs `MSYS_NO_PATHCONV=1`, or it becomes a paid prompt.
- Tools: `tools/cost_truth.py` (the bill), `tools/token_backtest.py` (what-ifs), `tools/memhalt.ps1` (pause a job for RAM).
