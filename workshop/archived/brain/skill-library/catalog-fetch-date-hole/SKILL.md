---
name: catalog-fetch-date-hole
description: Use this whenever you doubt how current brain/library/catalog.jsonl is, because its fields record year but never when a row was fetched or its url and license last checked.
---

# catalog-fetch-date-hole

1. Run `grep -o '"type": "[a-z]*", "source": "[a-z.]*"' brain/library/catalog.jsonl | sort | uniq -c | sort -rn` to size each group.
2. Take the largest group and list its year range with awk.
3. Print a proposed fetched_utc and url_checked_utc per group as a terminal sketch.
4. Argue for changing the write rule over patching 81669 rows. Do not edit the catalog.

Born from: negative-space. Lens: Meadows's leverage ladder. Parents: catalog-admission-gaps, fetch-failure-date-gap.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
