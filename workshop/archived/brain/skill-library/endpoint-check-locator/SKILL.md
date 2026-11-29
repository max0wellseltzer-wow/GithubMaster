---
name: endpoint-check-locator
description: Finds each guarantee the fire drills claim and checks whether lab progress places the check at the consuming end or lower. Use this whenever a drill result is promoted into a rule.
---

# endpoint-check-locator

1. Run `grep -n -i -E 'promot|pass|fail' brain/_drills/2026-10-27_fire-drill-1.md brain/_drills/2026-10-27_fire-drill-2.md | cut -c1-140`.
2. For each guarantee, search tv-lab/progress.txt for who enforces it, as in the errata E6 line where a broken capture refuses.
3. Report which checks sit at the endpoint and which sit lower, and what a lower check leaves unpaid. Change nothing.

Born from: promotion-tax. Lens: End-to-end argument. Parents: errata-endpoint-reread, controlled-fire.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status EMPTY. Not yet shown to help on a real task.
