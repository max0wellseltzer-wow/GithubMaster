---
name: parentless-foundry-residual
description: Isolates the 341 skill-foundry rows in LINEAGE.jsonl with no parents by prompt text and date, so the unexplained births can be traced in groups. Use this whenever you ask where the ledger's skills came from.
---

# parentless-foundry-residual

1. Count the parentless skill-foundry rows and show the biggest prompt groups with `python -I -c "import json,collections as c;f=[x for x in map(json.loads,open('skill-library/lineage-ledger/LINEAGE.jsonl',encoding='utf-8')) if 'skill-foundry' in str(x.get('operator')) and x.get('parents')==[]];print(len(f));[print(n,str(p)[:80]) for p,n in c.Counter(x.get('prompt') for x in f).most_common(10)]"`.
2. Also group them by date.
3. Peel off the largest groups and see what remains.
4. Report only.

Born from: max-wish. Lens: pilot. Parents: skill-maestro, ledger-missing-parent-rows.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 2, 2). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
