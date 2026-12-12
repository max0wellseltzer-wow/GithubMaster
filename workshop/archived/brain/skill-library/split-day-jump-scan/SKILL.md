---
name: split-day-jump-scan
description: Scans stock daily files for one-day close ratios that look like an unadjusted split and lists them with the nearest simple ratio. Use this whenever a stock file feeds returns.
---

# split-day-jump-scan

1. Run `head -40 tv-harvest/harvest/witness.py` from the repo root. It prints the header describing how two witnesses must agree on a factor and what the action ledger is.
2. Scan daily close ratios below 0.4 or above 2.5 and snap each to the nearest simple ratio, such as 2:1 or 1:10.
3. Look each hit up in the action ledger the header describes.
4. Print the hits the ledger does not know, ordered by ratio size.

Parents: benford (leading-digit anomaly test) x tolerance-edge (where a threshold really flips) x P2-grep-corpus-before-saying-missed

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
