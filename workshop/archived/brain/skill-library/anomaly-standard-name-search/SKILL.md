---
name: anomaly-standard-name-search
description: Finds the textbook name of a market anomaly before anyone calls it new. Use this whenever a screener or backtest turns up a pattern and the word new, novel or discovery is about to be written.
---

# anomaly-standard-name-search

1. Write what the pattern is in finance vocabulary (momentum, reversal, turn-of-month, post-earnings drift) rather than our phrasing.
2. Run `python ../protocol-kit/scripts/pk.py queries "STANDARD NAME" "statement"` and record the exact queries used.
3. Grep GRAVEYARD.md and DECISIONS.md for the same name.
4. Label KNOWN, KNOWN-REDERIVED or NEW-TO-SEARCH with the queries beside it.

Parents: folklore-event-test (anomaly as named folklore) x negative-space (list what the text never searched) x NOVELTY gate, P1

Status: Method using protocol-kit's commands; not yet tested on this project.
