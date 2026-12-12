---
name: plant-kill-ratio-tail
description: Counts plant kill ratios in tv-screener/errata.md and reports every entry below full kill. Use this whenever an errata entry claims its plants were all killed.
---

# plant-kill-ratio-tail

1. Tally ratios with `grep -o '[0-9]* of [0-9]* killed' tv-screener/errata.md | sort | uniq -c`.
2. A full ratio caps the downside; any lower ratio leaves it open. List those entries by E number.
3. Check whether skill-library/skill-maestro/references/LEARNING_LIMITS_2026-10-22.md names that gap. Stop when each partial ratio has an E number.

Born from: bounded-fascination. Lens: Convexity. Parents: plant-ledger, errata-inner-reader.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
