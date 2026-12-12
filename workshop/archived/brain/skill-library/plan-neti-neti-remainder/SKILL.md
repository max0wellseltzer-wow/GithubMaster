---
name: plan-neti-neti-remainder
description: Use this whenever PLANS_IN_USE.md lists several plans and you want each one's unique job, found by striking every job another plan also claims, with plans left empty named as merge candidates.
---

# plan-neti-neti-remainder

1. Read PLANS_IN_USE.md and build a table of plan against the jobs it is used for.
2. Run python plans/plans_in_use.py mined and note any plan reading under 100%.
3. For each plan, strike every job that another plan also claims. What remains is its unique job.
4. Report plans with an empty remainder and jobs claimed by no plan. Print in chat and leave the file unedited.

Born from: free-play. Lens: Neti neti (Vedanta). Parents: skill-maestro, branch-harvester.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Not yet run on real work.
