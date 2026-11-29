---
name: ripe-seed-room-list
description: Use this whenever a ripe seed in the primordial-soup ledger might get its first bud or cross, to list what must be set aside so only that seed stays in view.
---

# ripe-seed-room-list

1. Run `python -X utf8 -c "import json,collections as c;r=[json.loads(l) for l in open('brain/ideas/2026-11-01_primordial-soup/ledger.jsonl',encoding='utf-8')];print(c.Counter((str(x.get('fate')),str(x.get('track'))) for x in r if 'name' in x))"`.
2. Pick rows whose fate reads ripe. Other fates and cost rows are what contracts.
3. Print each ripe row's name, reactor and object.
4. Propose a backup list for Max to approve. Never write it.

Born from: wish. Lens: Tzimtzum. Parents: ledger-fate-by-track, soup-cost-per-name.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
