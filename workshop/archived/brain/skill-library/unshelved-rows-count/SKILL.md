---
name: unshelved-rows-count
description: Counts catalog rows with no subject, LoCC or shelf and checks whether tv-core/progress.txt ever cites the catalog. Use this whenever a library lookup is tempted to filter by usefulness first.
---

# unshelved-rows-count

1. Banned skill: searching pg_catalog.csv for titles useful to research. The cage allows only rows that no subject query can reach.
2. Run `echo $(grep -c ',,,$' brain/library/_cache/pg_catalog.csv) of $(wc -l < brain/library/_cache/pg_catalog.csv) rows have no subject, LoCC or shelf`.
3. Run `grep -c -i "catalog" tv-core/progress.txt`. A zero means the project has not touched those rows.
4. Report the share. Never modify the cache.

Born from: cagewright. Lens: Zhuangzi's useless tree. Parents: skill-maestro, catalog-url-twins.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
