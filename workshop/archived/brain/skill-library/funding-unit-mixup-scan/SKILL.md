---
name: funding-unit-mixup-scan
description: Catches code and tables that treat Kraken's absolute funding rate (quote currency per unit) as if it were the relative rate (fraction per hour). Use this whenever a funding number feeds a cost or carry calculation.
---

# funding-unit-mixup-scan

1. Run `grep -rnE "fundingRate|relativeFundingRate" tv-harvest tv-lab` from the repo root. It prints every use of either field with its file and line number.
2. For each hit, note which of the two fields it reads and what unit the surrounding text claims.
3. Divide the absolute rate by price on one stored row, compare the result with the relative field, and print the residual.
4. List every place where the unit claim and the field disagree.

Parents: tolerance-edge (find where the answer really flips) x order-of-magnitude (round to powers of ten) x VERIFY-instrument-validity-domain

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
