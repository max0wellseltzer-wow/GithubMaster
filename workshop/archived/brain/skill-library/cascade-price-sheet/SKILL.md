---
name: cascade-price-sheet
description: Prices item 8, the test-gated cascade, from recorded numbers only. Use this whenever a cheaper model could try first and step up after a failed test.
---

# cascade-price-sheet

1. Run `grep -n "G1\|^8[.)]" WORKLIST_2026-10-06.md | cut -c1-220` to read item 8 and G1.
2. List tiers cheap, middle and top. Fill pass rate and cost per call only from recorded runs, otherwise write unpriced.
3. Expected cost is c1 + (1-p1)*c2 + (1-p1)(1-p2)*c3. Compare it with c3 alone and leave unpriced cells visible.

Born from: empty-job. Lens: Wabi-sabi. Parents: gated-divergence, dead-reckoning-cone.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status EMPTY. Not yet shown to help on a real task.
