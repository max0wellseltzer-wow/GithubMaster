---
name: atlas-empty-cells
description: Counts table rows under each heading of the usage atlas to show the best entry per section and which sections are empty. Use this whenever the atlas is republished.
---

# atlas-empty-cells

1. Run `awk '/^#/{if(h)print n,h;h=$0;n=0;next}/^\|/{n++}END{print n,h}' brain/ideas/2026-10-31_usage-atlas.md`.
2. Mark headings with zero rows as empty cells.
3. For the others, name the strongest row. Report only and do not publish.

Born from: birth-by-use. Lens: MAP-Elites. Parents: usage-atlas-open-question-map, usage-atlas-review-date.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
