---
name: catalog-admission-gaps
description: Computes per source the blank license, blank year and blank free_text_url in brain/library/catalog.jsonl and proposes an admission rule at pull time. Use this whenever you plan to clean the catalog row by row.
---

# catalog-admission-gaps

1. Stream the catalog and count blanks per source and field with `python -I -c "import json,collections as c;n=c.Counter();[n.update([(d['source'],k) for k in ('license','year','free_text_url') if d.get(k) in (None,'')]) for d in map(json.loads,open('brain/library/catalog.jsonl',encoding='utf-8'))];print(sorted(n.items()))"`.
2. From that output, show which source carries most of the 55,594 blank licenses and 12,812 null years.
3. Propose one puller rule, admitting only rows with a license, and state how many rows it would reject.
4. Report only, and do not rewrite the catalog.

Born from: negative-space. Lens: pilot. Parents: moment-whisper, plan-card-fold.

Status: Method judged by two blind Sonnet judges (useful 3, 2; fascinating 1, 1). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
