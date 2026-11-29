---
name: progress-growth-endpoint-check
description: Use this whenever tv-core/progress.txt keeps growing in one file. It measures the growth and asks which guarantees only a reader at the endpoint can give.
---

# progress-growth-endpoint-check

1. Run `awk '/^Session/{s++} /^D[0-9]+/{d++} END{print s+0" session lines, "d+0" D lines, "NR" lines"}' tv-core/progress.txt`.
2. Run `wc -c tv-core/progress.txt` and divide by the line count.
3. List claims in it that only a test at the endpoint could confirm.

Born from: wish. Lens: End-to-end argument. Parents: endpoint-check-locator, progress-year-later-glossary.

Status: Method judged by two blind Sonnet judges (useful 2, 1; fascinating 2, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
