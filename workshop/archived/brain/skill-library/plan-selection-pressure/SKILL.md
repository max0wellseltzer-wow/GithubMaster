---
name: plan-selection-pressure
description: Lists each plan in PLANS_IN_USE.md with the conflict it resolves and whether any test selects for it. Use this whenever a plan is kept, retired or copied without anyone being able to say why it survives.
---

# plan-selection-pressure

1. List entries with `grep -n -E '^#|^\*\*' PLANS_IN_USE.md | head -40`.
2. Per plan, name the two forces in tension and the arrangement chosen. Write "none found" if the file never says.
3. Check whether `python plans/plans_in_use.py mined` or plans/plan_appendix/ covers the plan. Uncovered plans are bred but not understood.
4. Note the Lem source is unread, so this is my inference. Change nothing.

Born from: outside. Lens: Alexander's pattern language. Parents: decision-renumber, alien-anthropologist.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
