---
name: catalog-empty-field-share
description: Report how often license, authors and free_text_url are empty by source in the catalog. Use this whenever a use of catalog items depends on those fields being filled.
---

# catalog-empty-field-share

1. Run `python -I -c "import json;r=[json.loads(l) for l in open('brain/library/catalog.jsonl',encoding='utf-8')];[print(s,len(g),*[round(sum(not x.get(k) for x in g)/len(g),3) for k in ('license','authors','free_text_url')]) for s in sorted({x['source'] for x in r}) for g in [[x for x in r if x['source']==s]]]"` to print source, rows and empty shares.
2. Lay the output out as a table.
3. State that an empty license means unknown, not free to use.
4. Name the one field everything downstream relies on.

Born from: round-one. Lens: pilot. Parents: catalog-admission-gaps, catalog-dup-ladder.

Status: Method judged by two blind Sonnet judges (useful 2, 1; fascinating 0, 0). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
