---
name: usage-atlas-conditions-map
description: Use this whenever the usage atlas page needs review, to check which recorded function names the conditions under which it was performed, including date, session, or count, and to flag those that name none.
---

# usage-atlas-conditions-map

1. Run `grep -n '^#' brain/ideas/2026-10-31_usage-atlas.md` to list each section heading, which stands for one function the atlas records.
2. For each heading, ask how that function is carried out in the record and under which conditions, reading the lines beneath it.
3. Run `grep -c -E '20[0-9]{2}-[0-9]{2}-[0-9]{2}|session|[0-9]+ (uses|calls|times)' brain/ideas/2026-10-31_usage-atlas.md` to count lines naming a date, session, or count.
4. Flag each section whose lines name none of those conditions, and report it as a function with no stated environment.

Born from: register. Lens: Biomimicry. Parents: usage-atlas-review-date, usage-atlas-open-question-map.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
