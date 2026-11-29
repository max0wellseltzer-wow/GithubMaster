---
name: crdt-fit-check-plan
description: Use this whenever plans/PLAN.md needs a verdict on whether CRDT-style set merging does real work there or is only an analogy.
---

# crdt-fit-check-plan

1. Run `sort plans/PLAN.md | uniq -c | sort -rn | head -5` to see which repeated lines a set union would collapse.
2. Count numbered lines with `grep -c '^[0-9]*\. ' plans/PLAN.md`. These depend on order and would not merge freely.
3. Picture being one line in a replica and decide whether two copies of you could merge without conflict.
4. Say "analogy only" if collapsed lines carry distinct meaning. Change nothing.

Born from: mechanism. Lens: Synectics. Parents: cold-reader-round, plan-card-fold.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
