---
name: plant-kill-aggregation
description: Use this whenever tv-screener errata kill counts need checking as real information aggregation from independent plants, or only as a loose analogy to how market prices gather information.
---

# plant-kill-aggregation

1. Run `grep -oE '[0-9]+ of [0-9]+ killed' tv-screener/errata.md | sort | uniq -c | sort -rn | head -n 5` to list the most common kill counts.
2. Check whether each count comes from its own plant set, since a repeated set adds no independent evidence.
3. Name the forces that collide in each errata entry and the recurring arrangement that settles them.
4. If the counts add no independent evidence, call the market comparison an analogy and say so.

Born from: fascination. Lens: Alexander's pattern language. Parents: plant-kill-ratio-tail, errata-plant-coverage.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
