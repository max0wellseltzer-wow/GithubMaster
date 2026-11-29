---
name: lean-guide-cold-return-price
description: Use this whenever a session returns to brain/library/lean-study/GUIDE.md after an idle gap. It prices a cold full read against a short handoff and names who never sees the 5.3% re-write figure.
---

# lean-guide-cold-return-price

1. Run `awk '{b+=length($0)+1; if(NR==40)h=b} END{print b, h, h*100/b}' brain/library/lean-study/GUIDE.md` for full bytes, first 40 lines and the percentage.
2. Compare those two sizes as cold return against handoff.
3. State that the cause of the 5.3% re-writes is open.
4. Name who needs to see that figure and what they would change.

Born from: empty-job. Lens: Meadows on information flows. Parents: lean-guide-read-vs-failed-tax, lean-study-reread.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
