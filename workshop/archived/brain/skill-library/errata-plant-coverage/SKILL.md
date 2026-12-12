---
name: errata-plant-coverage
description: Use this whenever an append-only errata file guides method choice. It counts plant-test mentions against lines, then sorts uncovered entries as clear, complicated, complex or chaotic.
---

# errata-plant-coverage

1. Run `awk '/tests\/plants\//{p++} END{print p+0, NR}' tv-screener/errata.md`.
2. The surprise: 396 lines grew over days, yet only plant mentions show a killable check.
3. Sort entries without a plant. Clear gets a rule, complicated gets analysis, complex gets a probe, chaotic goes to Max.
4. Report the method mismatch only.

Born from: birth-by-use. Lens: Cynefin. Parents: errata-plants-reconciliation, errata-entry-census.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
