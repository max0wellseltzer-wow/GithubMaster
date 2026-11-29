---
name: catalog-ground-profile
description: Use this whenever the overlay in shared/fascination.chain.jsonl is carried toward brain/library/_cache/pg_catalog.csv, to show which overlay terms have anything in the catalog to root in.
---

# catalog-ground-profile

1. Run `cut -d, -f2 brain/library/_cache/pg_catalog.csv | sort | uniq -c | sort -rn | head -5`.
2. Read recent overlay terms with `tail -n 3 shared/fascination.chain.jsonl | cut -c1-300`.
3. Run grep -ci with each term on the catalog. A zero means no ground.
4. Report matched and unmatched terms. Write to neither file.

Born from: wish. Lens: Sower (Mark 4). Parents: catalog-exclusion-receipt, catalog-readback-record.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
