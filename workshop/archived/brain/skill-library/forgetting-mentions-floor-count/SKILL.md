---
name: forgetting-mentions-floor-count
description: Follows the pull between brain/ideas/2026-10-31_what-forgetting-costs.md and plans/PLAN.md to one count of forgetting words in the plan, with a stated stop. Use this whenever the cost of forgetting is argued without a number.
---

# forgetting-mentions-floor-count

1. Run `grep -c -i -E 'forget|forgot|rediscover|re-derive' plans/PLAN.md` to get the single count.
2. Run `grep -n -i -E 'forget|forgot|rediscover|re-derive' plans/PLAN.md | head -n 5 | cut -c1-120` and read only those five hits.
3. Stop there. Do not read the other lines or recount with new words.
4. State that the count is a floor, since a forgotten thing leaves no line, and name the question no count answers, what was lost that nobody wrote down.

Born from: bounded-fascination. Lens: Koan practice. Parents: stop-line-contrary-count, forgetting-cost-convexity.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
