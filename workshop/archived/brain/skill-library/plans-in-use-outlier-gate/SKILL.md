---
name: plans-in-use-outlier-gate
description: Use this whenever a newer plan or skill is proposed to replace one listed in PLANS_IN_USE.md, to surface the one plan under the headline percentage and require an outside test before the successor is accepted.
---

# plans-in-use-outlier-gate

1. Run `grep -n '[0-9]%' PLANS_IN_USE.md | grep -v '100%' | head -20` to list every percentage line below 100.
2. Name the plan behind each line. That plan is the case the summary hides, so read it first.
3. For any proposed successor, require a check run by something other than the successor or its author, for example plans/plans_in_use.py mined output read by a different session.
4. Write the verdict as accepted, held or rejected, with the outside check named. Never let the successor sign off itself.

Born from: outside. Lens: Parable of the lost sheep (Luke 15). Parents: skill-maestro, report-replay.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
