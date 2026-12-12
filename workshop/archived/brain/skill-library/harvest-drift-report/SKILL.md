---
name: harvest-drift-report
description: Reports every skill whose harvester output changed between two runs, with both clocks, so the brain sees its own state move. Use this whenever harvest.py has run on more than one day.
---

# harvest-drift-report

1. Run `python3 -I -c "import json;R=[json.loads(l) for l in open('brain/ideas/2026-11-01_primordial-soup/harvest_runs.jsonl',encoding='utf-8') if l.strip()];by={}
for r in R:
  if r.get('status')=='RAN': by.setdefault(r['name'],[]).append(r)
ch=[(n,v[-2]['at'],v[-1]['at']) for n,v in by.items() if len(v)>1 and v[-1]['out_sha']!=v[-2]['out_sha']];print(len(by),'skills run more than once:',sum(len(v)>1 for v in by.values()),'; changed:',len(ch));[print(' ',*c) for c in ch[:20]]"`.
2. Zero changed with many run twice means the subjects held still between the clocks; zero run twice means the report has nothing to compare yet and says so.
3. For each changed skill, open both outputs in harvest_runs.jsonl and name what moved. Write nothing.

Born from: birth-by-use. Lens: Lindy. Parents: anchor-growth-since-seal, chain-quiet-days.

Status: Method judged by a living Claude (session_012R3CnbBysR87cJLVKjk7Xs (living Claude, cloud), 2026-11-05; useful 2, fascinating 2; Max spot-checks a sample). Its commands ran, status PASS. Not yet shown to help on a real task.
