---
name: cadence-names-in-tests
description: Use this whenever shared/cadence.chain.jsonl lists recurring duties, to assume the chain has already failed and check whether tv-screener/tests.json covers any of them.
---

# cadence-names-in-tests

1. Run `python -X utf8 -c "import json;t=open('tv-screener/tests.json',encoding='utf-8').read();[print(n,t.count(n)) for n in sorted({json.loads(l)['body'].get('name') for l in open('shared/cadence.chain.jsonl',encoding='utf-8')}-{None})]"`.
2. A count of 0 is a coverage assumption with no test text behind it.
3. Check seq has no gaps with `tail -n 2 shared/cadence.chain.jsonl | cut -c1-200`.
4. Write one sentence per zero name on how it fails unseen.

Born from: counterweight. Lens: Klein's premortem. Parents: cadence-evidence-census, mutation-survivor-recurrence.

Status: Method judged by two blind Sonnet judges (useful 3, 3; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
