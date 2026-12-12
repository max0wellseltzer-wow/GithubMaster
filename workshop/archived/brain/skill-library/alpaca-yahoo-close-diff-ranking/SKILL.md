---
name: alpaca-yahoo-close-diff-ranking
description: Ranks symbols by the disagreement between Alpaca and Yahoo daily closes and sorts the disagreements into corporate actions, missing bars and noise. Use this whenever two stock sources are in use.
---

# alpaca-yahoo-close-diff-ranking

1. Run `grep -nEi "compare|argparse|add_argument|def main" tv-harvest/harvest/alpaca_daily.py` from the repo root. It prints the compare command's definition and arguments. Run that command to get both directories side by side.
2. Compute per-day relative differences and a MAD scale per symbol.
3. Bin days beyond five MADs as split-like ratio, missing bar, or small drift.
4. Report counts per bin and the top ten symbols.

Parents: convolve-signals (a-minus-b gap with MAD scale) x feed-revision-rate (age-tabulated disagreements) x STEERING-S1-hunt-the-mismatch

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
