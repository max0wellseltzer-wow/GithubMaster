---
name: ratio-floor-report
description: Reports the OBJECT to META ratio of a session and flags it when under one to four. Use this whenever a session summary is due and the work felt mostly about process.
---

# ratio-floor-report

1. Run `pk.py ledger LOG` and read the counts and ratio.
2. Compare the ratio with the one-to-four floor and print the margin.
3. List the three longest META runs with their notes.
4. Put the report at the head of the summary and include the counts in full.

Parents: balance-scale (two-sided ledger with a net tilt) x base-rate-view (compare with a baseline) x DRIFT

Status: Method using protocol-kit's commands; not yet tested on this project.
