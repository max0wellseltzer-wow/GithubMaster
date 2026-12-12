---
name: rule-signal-sequence-oracle
description: Banks the sequence of counts a trading rule emits and queries an outside oracle for a known pattern. Use this whenever a rule produces integer sequences, such as run lengths or signals per month.
---

# rule-signal-sequence-oracle

1. Compute the rule's signal run lengths on fixed data and save them to a file.
2. Run `python ../protocol-kit/scripts/pk.py oeis N1 N2 N3 ...` with the first terms to get the query URL.
3. Run the query by hand outside TradingView and record hit or no hit.
4. Treat a hit as a lead graded S3, never as proof.

Parents: event-time (activity-based counting) x interval-merge (run and gap lengths) x STEERING S6

Status: Method using protocol-kit's commands; not yet tested on this project.
