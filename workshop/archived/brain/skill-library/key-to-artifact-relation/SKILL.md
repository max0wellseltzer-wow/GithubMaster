---
name: key-to-artifact-relation
description: Compares the fetch ledger and the bar manifest by relation only, key to artifact with size, and counts repeats. Use this whenever a promoted source needs its unpaid upkeep shown.
---

# key-to-artifact-relation

1. Strip the names: both files map a key to an artifact with a size or hash, and both may repeat a key.
2. Run `awk -F'\t' 'NR>1{n[$4]++} END{for(u in n) if(n[u]>1) d++; print d+0, "urls fetched twice"}' brain/library/fetched.tsv`.
3. Run `cut -d'"' -f4 data/stocks/MANIFEST.jsonl | sort | uniq -c | awk '$1>1' | wc -l` for symbols with more than one line.
4. Report both counts as upkeep owed, with no verdict.

Born from: promotion-tax. Lens: Gentner structure mapping. Parents: feed-revision-rate, plant-ledger.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
