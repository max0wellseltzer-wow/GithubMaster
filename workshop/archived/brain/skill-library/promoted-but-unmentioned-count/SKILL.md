---
name: promoted-but-unmentioned-count
description: Use this whenever a lineage promotion needs its bill read from the guard log, by counting registered skills that tv-guard never names.
---

# promoted-but-unmentioned-count

1. Run `python -c "import json;p=open('tv-guard/progress.txt',encoding='utf-8').read();r=[json.loads(l)['skill'] for l in open('skill-library/lineage-ledger/LINEAGE.jsonl',encoding='utf-8')];print(len(r),sum(s in p for s in r))"` to print promoted rows and how many names appear in the guard log.
2. Report the operator and chooser of the last row as read, with no verdict.
3. Read the D-lines of tv-guard/progress.txt and list what each cost in sessions.
4. State the unpaid remainder as the difference. Change nothing.

Born from: promotion-tax. Lens: Satipatthana. Parents: skill-maestro, skill-foundry.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
