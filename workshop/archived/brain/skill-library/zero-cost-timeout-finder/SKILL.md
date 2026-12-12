---
name: zero-cost-timeout-finder
description: Use this whenever a handoff cites benchmark rows, to find $0 costs beside a timeout, which neither fact shows alone.
---

# zero-cost-timeout-finder

1. Run `grep -n -i -E 'timeout|timed out|[$]0' brain/handoffs/2026-11-01_0256_db02b806.md`.
2. A line matching both is a blend, a run that cost nothing yet never finished. Treat that $0 as unknown, not zero.
3. If the handoff holds no benchmark rows, say so and stop.
4. Report the row, its stated cost and which source would give the true cost. Edit nothing.

Born from: empty-job. Lens: Conceptual blending. Parents: cost-myth-test, handoff-line-action-count.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
