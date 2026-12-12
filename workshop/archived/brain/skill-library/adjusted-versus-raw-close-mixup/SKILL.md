---
name: adjusted-versus-raw-close-mixup
description: Checks that a stock study uses one price basis throughout by comparing a file's close with the adjusted close around known dividends and splits. Use this whenever two columns named close appear in one pipeline.
---

# adjusted-versus-raw-close-mixup

1. Run `grep -niE "close|adj" tv-harvest/harvest/us_stocks.py` from the repo root. It prints the price columns this writer produces. Then open one stock file it wrote and list its price columns.
2. On a split date, compute the close ratio and the adjusted close ratio.
3. Run `grep -rniE "adj|close" tv-screener/screener tv-lab` to see which column each loader reads.
4. Print the residual between the ratio and the adjustment factor, and name any loader reading the wrong basis.

Parents: data-hygiene (trust checks for a price source) x warmup-sufficiency (indicator seed depends on history) x VERIFY-residual-printed

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
