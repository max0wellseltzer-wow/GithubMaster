---
name: catalog-exclusion-receipt
description: Use this whenever a scan of brain/library/_cache/pg_catalog.csv finishes without error, so the success leaves a receipt of what the result is not. Counts rows left after each exclusion.
---

# catalog-exclusion-receipt

1. Run `awk -F, 'NR>1{t[$2]++} END{for(k in t) print k, t[k]}' brain/library/_cache/pg_catalog.csv | sort` to count every Type value.
2. Check `wc -l brain/library/_cache/pg_catalog.csv` prints 90931, header included.
3. Exclude one thing at a time (not Text, not en, no Authors, no Subjects) and note the count left after each.
4. Print the receipt as lines like "not X, N removed, M remain" for the user to paste. Do not write the file.

Born from: operation. Lens: Neti neti (Vedanta). Parents: unshelved-rows-count, catalog-readback-record.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
