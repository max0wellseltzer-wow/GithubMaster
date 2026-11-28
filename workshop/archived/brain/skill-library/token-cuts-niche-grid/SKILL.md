---
name: token-cuts-niche-grid
description: Builds a grid of each token cut against measured, tried or untested status and names the empty cells the note never fills. Use this whenever choosing the next token cut to try.
---

# token-cuts-niche-grid

1. Run `awk '/^#+ /{h++} /%/{p++} END{print h+0" headings, "p+0" lines with a percent figure, "NR" lines"}' brain/ideas/2026-10-29_token-cuts.md`.
2. List each heading as a row. Add columns for measured saving, restart dependence and outcome after trying.
3. The last line gives 12-19% extra cost for a 5 min case. Use it as the one filled cell to compare others against.
4. Report the empty cells and the best-evidenced cut per row. Do not edit the note.

Born from: negative-space. Lens: MAP-Elites. Parents: token-cut-receipt-audit, mutation-niche-grid.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
