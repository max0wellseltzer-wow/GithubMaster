---
name: decision-ids-that-never-reached-the-plan
description: Counts decision numbers in MASTERFILE.md that survive in plans/PLAN.md and those that die there. Use this whenever you must say which decisions recombined or went unused.
---

# decision-ids-that-never-reached-the-plan

1. Count ids present in both files with `grep -o "D[0-9][0-9]*" MASTERFILE.md plans/PLAN.md | sort -u | cut -d: -f2 | sort | uniq -c | awk '$1==2' | wc -l`.
2. Change the awk test to `$1==1` for ids in one file only. Those are the unused ones, so read them before judging.
3. Check the old D69-D129 numbers for recombination (old + 23). Report counts with denominators.

Born from: evo. Lens: Zhuangzi's useless tree. Parents: decision-renumber, plan-card-fold.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
