---
name: git-time-order
description: Check from git history that one file was first committed before another - a plan before its results. Use on any sealed or pre-registered claim; typed dates don't count.
---

# git-time-order

`python -I -B scripts/order.py EARLIER_FILE LATER_FILE` run inside the repo. Git times can be set by hand; pushed commits and external seals are stronger.

Parents: Trap X1 x this session's commit-before-run habit

Status: Tool: its selftest passes; its usefulness here is not yet measured.
