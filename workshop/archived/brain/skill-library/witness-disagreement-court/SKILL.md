---
name: witness-disagreement-court
description: Lists the days when two price witnesses disagree on a split factor and shows what the tie-breaking third source says. Use this whenever a stock file is rescaled.
---

# witness-disagreement-court

1. Run `head -n 60 tv-harvest/harvest/witness.py` to read the docstring with the court rules.
2. Run `grep -n -i -E "disput|ledger|factor" tv-harvest/harvest/witness.py` to find and list the disputed days.
3. For each, show the two factors and the third witness's factor from iex_hist.py or an 8-K.
4. Mark each AGREED, SPLIT or UNRESOLVED and report the counts.

Parents: handicap-test (evidence scored by cost to fake) x gate-registry (gate armed only with proof) x HONESTY-credit-honestly

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
