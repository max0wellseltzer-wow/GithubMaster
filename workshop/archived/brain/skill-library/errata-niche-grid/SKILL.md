---
name: errata-niche-grid
description: Lays tv-ledger/errata.md out as a grid of date by error kind, picks the best entry per cell, and lists empty cells as what the ledger never records. Use this whenever a new erratum is considered complete.
---

# errata-niche-grid

1. Run `grep -oE '20[0-9]{2}-[0-9]{2}-[0-9]{2}' tv-ledger/errata.md | sort | uniq -c` to see entries by date.
2. Make a grid with dates as rows and kinds as columns, such as data, code, claim and process.
3. Put the most complete entry in each cell. Empty cells are the gaps.
4. Check each entry for found-on versus happened-on dates, which results it touched, and whether it was re-run. Report gaps; never append.

Born from: negative-space. Lens: MAP-Elites. Parents: skill-maestro, mutation-niche-grid.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
