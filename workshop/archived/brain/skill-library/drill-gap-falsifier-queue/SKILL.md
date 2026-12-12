---
name: drill-gap-falsifier-queue
description: Turns each fire drill gap into a node with a test, a written falsifier and a five-step why chain, untested nodes last. Use this whenever the next drill is being planned and gaps need an order.
---

# drill-gap-falsifier-queue

1. Run `grep -n -i -E 'gap|task' brain/_drills/2026-10-27_fire-drill-1.md` to list the seven tasks and gaps.
2. Per gap write the test, then the observation that would prove the gap closed wrongly.
3. Ask why five times. Name one skipped branch at each level.
4. Rank tested nodes first, untested last. Report only.

Born from: register. Lens: Five Whys. Parents: drill-two-columns, drill-shared-claims-section.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
