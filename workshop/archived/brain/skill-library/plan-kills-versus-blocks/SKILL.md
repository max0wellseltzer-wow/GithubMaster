---
name: plan-kills-versus-blocks
description: Reduces the plan and the guard chain to two counts, kill lines and blocked actions, to show the difficulty in its simplest form. Use this whenever the plan is cited as having been enforced.
---

# plan-kills-versus-blocks

1. Run `grep -c -e '- kill:' plans/PLAN.md; grep -c '"exit_code":2' tv-guard/data/session.chain.jsonl`.
2. Treat kill lines as the population that could die and blocked events as deaths observed.
3. State the ratio plainly and what the chain cannot show, namely which kill matches which block.
4. Report only.

Born from: evo. Lens: Shannon's simplification. Parents: block-reason-census, depth-in-the-nooks.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
