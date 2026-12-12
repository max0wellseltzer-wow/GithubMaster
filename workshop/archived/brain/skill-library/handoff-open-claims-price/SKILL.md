---
name: handoff-open-claims-price
description: Lists the unresolved claims in a handoff and prices each by how many next steps depend on it. Use this whenever a handoff passes along corpus findings that the next session may act on as if they were settled.
---

# handoff-open-claims-price

1. Run `grep -n -i -E 'Efimov|Grok|31 vectors|dimension' brain/handoffs/2026-11-01_0256_db02b806.md | cut -c1-140` to find the open claims.
2. For each claim, write the contrary fact that would sink it and place it before the claim.
3. Count the later steps in the handoff that rely on it and rank claims by that count.
4. Draft a corrected line for the next handoff. Do not edit this one.

Born from: empty-job. Lens: Darwin's golden rule. Parents: beginner-steps, playbook-from-results.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
