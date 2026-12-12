---
name: recent-catalog-slice-vs-test-gaps
description: Use this whenever the Gutenberg catalog cache is cited as ready, to size the October 2026 slice and set it beside the TEST-GAP entries in tv-forward/errata.md, so the unpaid cost shows before more is added.
---

# recent-catalog-slice-vs-test-gaps

1. Run `awk -F, 'NR>1 && $3 ~ /^2026-10/' brain/library/_cache/pg_catalog.csv | wc -l; grep -c "TEST-GAP" tv-forward/errata.md` to print the new-row count, then the unpaid test gaps.
2. Treat the first number as what was promoted into the cache this month.
3. Read the E5 line in tv-forward/errata.md and note which test was left unpaid.
4. Name one thing that must shrink or wait, such as the slice consumers read, so the gap can be paid first. Report only.

Born from: promotion-tax. Lens: Tzimtzum. Parents: errata-introduced-date-gap, walk-forward-split.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
