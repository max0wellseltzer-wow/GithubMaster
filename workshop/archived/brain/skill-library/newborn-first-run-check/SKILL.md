---
name: newborn-first-run-check
description: Checks that every skill the living judge kept has at least one harvester run after its verdict time, so no newborn is cited untested. Use this whenever a living KEEP is counted as a working skill.
---

# newborn-first-run-check

1. Run `python3 -I -c "import json;V=[json.loads(l) for l in open('brain/ideas/2026-11-01_primordial-soup/living_verdicts.jsonl',encoding='utf-8') if l.strip()];R=[json.loads(l) for l in open('brain/ideas/2026-11-01_primordial-soup/harvest_runs.jsonl',encoding='utf-8') if l.strip()];k=[v for v in V if v['verdict']=='KEEP' and v.get('kind')=='new'];un=[v['id'] for v in k if not any(r['name']==v['id'] and r.get('status')=='RAN' and r['at']>=v['at'] for r in R)];print(len(k),'living KEEPs,',len(un),'never run after the verdict:',un)"`.
2. Zero never-run means every newborn was harvested after birth; it does not mean the run found anything.
3. Run harvest.py on each listed skill, or say why it cannot run here. Change no verdict.

Born from: birth-by-use. Lens: Stoic assent. Parents: jsonl-rows-without-clock, harvest-drift-report.

Status: Method judged by a living Claude (session_012R3CnbBysR87cJLVKjk7Xs (living Claude, cloud), 2026-11-05; useful 2, fascinating 1; Max spot-checks a sample). Its commands ran, status PASS. Not yet shown to help on a real task.
