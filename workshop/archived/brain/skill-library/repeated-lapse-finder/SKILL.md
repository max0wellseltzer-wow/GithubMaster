---
name: repeated-lapse-finder
description: Finds moments where several graders agree a prompt lapsed, to find real failures. Use this whenever a prompt scores well overall but a few turns look wrong.
---

# repeated-lapse-finder

1. Take the graded moments and keep those marked LAPSED by two or more graders.
2. For each, quote the rule sentence the prompt gave.
3. Cluster by rule and count lapses per rule.
4. Report the rules that lapse and mark the rest CANT-TELL.

Parents: rule-miner (extract rule-shaped sentences) x session-ledger (keep what each turn produced) x BLIND CALIBRATION

Status: Method only: not yet tested on this project.
