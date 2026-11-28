---
name: handoff-header-check
description: Use this whenever deciding if context headers would help brain/handoffs. It tests the false claim that every handoff explains itself once its filename is stripped.
---

# handoff-header-check

1. Run `head -qn 1 brain/handoffs/*.md | cut -c1-90 | sort | uniq -c | sort -rn | head`.
2. Count first lines that carry a date or session id. Those without one lose context as indexed chunks.
3. Run `ls brain/handoffs | cut -d_ -f1 | sort | uniq -c` to see which days have several handoffs.
4. If headers already exist, say the mechanism is only an analogy here.

Born from: mechanism. Lens: De Bono provocation. Parents: handoff-open-claims-price, brain-context-claim-check.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
