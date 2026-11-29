---
name: plan-inheritance-exclusions
description: Use this whenever a new project would start from plans/PLAN.md. It lists what must not be inherited, meaning resolved kill lines, citations of missing files and old dated entries, and sets a short daily read of the newest lines.
---

# plan-inheritance-exclusions

1. Run `grep -o -E "20[0-9]{2}-[0-9]{2}-[0-9]{2}" plans/PLAN.md | cut -c1-7 | sort | uniq -c` to see entry dates by month.
2. Run `grep -c "^- kill" plans/PLAN.md` for the number of kill lines.
3. List what a new project must not inherit. Candidates are kill lines already resolved, items naming missing files such as curate.py, and entries older than the newest month.
4. Daily practice. Read `tail -n 40 plans/PLAN.md` and report the stale lines. Edit nothing.

Born from: mechanism. Lens: Yoga darshana. Parents: prove-the-read, plan-card-fold.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
