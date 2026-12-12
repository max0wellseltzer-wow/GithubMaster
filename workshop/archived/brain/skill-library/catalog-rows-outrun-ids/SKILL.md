---
name: catalog-rows-outrun-ids
description: Use this whenever the pg catalog cache is read for repeated text numbers, since its line count is larger than its last text number, to count repeated ids and read one fixed row.
---

# catalog-rows-outrun-ids

1. Surprise: the file has 90931 lines, but its last Text number is 79861, so ids repeat or quoted fields span several lines.
2. Run `python -I -c "import csv,collections; r=list(csv.reader(open('brain/library/_cache/pg_catalog.csv',encoding='utf-8',errors='replace'))); c=collections.Counter(x[0] if x else '' for x in r[1:]); print(len(r)-1, len(c), sum(1 for v in c.values() if v>1))"` to print data rows, distinct ids, and ids seen more than once.
3. Sideways step, chosen before reading: run `sed -n '40000p' brain/library/_cache/pg_catalog.csv` and report its Text number and title.
4. Report the repeat count as the finding and change nothing.

Born from: birth-by-use. Lens: Oblique Strategies. Parents: record-row-append, catalog-type-census.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
