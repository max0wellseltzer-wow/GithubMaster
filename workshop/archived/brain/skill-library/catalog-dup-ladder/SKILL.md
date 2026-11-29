---
name: catalog-dup-ladder
description: Sorts catalog duplicates in brain/library/catalog.jsonl into exact-URL duplicates, which are safe to merge, and title-plus-year matches across sources, which need a human. Use this whenever you plan to deduplicate the catalog.
---

# catalog-dup-ladder

1. Count the urls that occur more than once, expecting 21, with `python -c "import json,collections as C; c=C.Counter(json.loads(l)['url'] for l in open('brain/library/catalog.jsonl',encoding='utf-8')); print(sum(v>1 for v in c.values()))"`, then print those urls with their ids.
2. Count lowercased (title, year) pairs that occur in more than one `source`, and print 10 samples with ids only.
3. Treat step 1 as a mechanical merge. Step 2 is review only, because a book and its scan share a title.
4. Report both numbers. Merge nothing.

Born from: lens-verbalized. Lens: pilot. Parents: skill-maestro, safe-bulk-edit.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
