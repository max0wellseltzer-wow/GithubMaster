---
name: organism-chain-who-gap
description: Use this whenever organism.chain.jsonl is cited as history, to show it holds one record and names no person who classified anything.
---

# organism-chain-who-gap

1. Run `python -c "import json;r=json.loads(open('shared/organism.chain.jsonl').readline());c=r['body']['by_class'];print(r['seq'],r['time_utc'],r['prev'],c['UNCLASSIFIED'],sum(c.values()))"` to print seq, time, prev link, unclassified count and total.
2. Report the unclassified share and that no field names who judged or who was affected.
3. Draft, without writing, one proposed line with a chooser field and a prior-total field for Max.

Born from: negative-space. Lens: Ubuntu. Parents: chain-seq-gap-count, fascination-chain-premortem-gap.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 3). Its commands ran, status PASS. Not yet shown to help on a real task.

Run on real work 2026-11-05 (cloud): one record, 27 of 71 unclassified, no chooser field; a line, no card (HARVEST_2026-11-05.md).
