---
name: soup-cost-per-name
description: Fills the soup ledger's hole, since cost rows carry a wave but no name or time. Use this whenever judging what a wave of the primordial soup cost per entry.
---

# soup-cost-per-name

1. Run `python -c "import json,collections as c;L=[json.loads(x) for x in open('brain/ideas/2026-11-01_primordial-soup/ledger.jsonl')];n=c.Counter(r['wave'] for r in L if 'name' in r);s=c.defaultdict(float);[s.__setitem__(r['wave'],s[r['wave']]+r['cost']) for r in L if 'cost' in r];print([(w,n[w],round(s[w],3)) for w in sorted(set(n)|set(s))])"`.
2. Read each tuple as wave, names, total cost.
3. Note that no row has a date. State the question more reasoning cannot settle, which wave ran when, and mark it owed to Max.

Born from: negative-space. Lens: Koan practice. Parents: fill-quality, ledger-missing-parent-rows.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
