---
name: catalog-url-twins
description: Group catalog rows that share a url or title into duplicate families, using a streaming pass. Use this whenever the catalog is counted or ranked and repeats could inflate it.
---

# catalog-url-twins

1. Stream brain/library/catalog.jsonl keeping only url and title: `grep -o '"url": "[^"]*"' brain/library/catalog.jsonl | sort | uniq -c | sort -rn | awk 'NR<=3{print} $1>1{f++} END{print f+0,"duplicate url families"}'` prints the three largest families (the first line is the largest) and the family count.
2. Repeat with `'"title": "[^"]*"'` after `tr A-Z a-z`, then merge families sharing either key.
3. Report family count, largest family and three examples.
4. Memory is 3.9 GB, so keep only hashes, not rows.

Born from: round-one. Lens: pilot. Parents: convergence-detector, hyperloglog.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 0, 0). Not yet run on real work.

Tested: its commands were run after repair, status EMPTY. Job not re-judged since.
