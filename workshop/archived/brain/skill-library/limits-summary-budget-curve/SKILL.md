---
name: limits-summary-budget-curve
description: Use this whenever the learning limits file is summarised, to measure how many of its claims survive at each byte budget, ordered by leverage level.
---

# limits-summary-budget-curve

1. Count bytes and claim lines in skill-library/skill-maestro/references/LEARNING_LIMITS_2026-10-22.md with Measure-Object and Select-String.
2. Tag each claim as parameter, rule, goal or paradigm.
3. For budgets of 250, 500, 1000, 2000 and 4000 bytes, keep claims from paradigm downward and record the share kept.
4. Print the table and the first budget that drops a rule, editing nothing.

Born from: wish. Lens: Meadows's leverage ladder. Parents: learning-limits-leverage-prereg, plan-item-leverage-order.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Not yet run on real work.
