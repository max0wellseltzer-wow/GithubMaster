---
name: empty-run-meaning-check
description: Lists harvester runs that came back empty and checks whether the skill's own text says what an empty result means. Use this whenever an empty run is about to be read as a clean bill.
---

# empty-run-meaning-check

1. Run `python3 -I -c "import json;R=[json.loads(l) for l in open('brain/ideas/2026-11-01_primordial-soup/harvest_runs.jsonl',encoding='utf-8') if l.strip()];E=sorted({r['name'] for r in R if r.get('empty')})
for n in E:
  t=open(f'skill-library/{n}/SKILL.md',encoding='utf-8',errors='replace').read().lower();print(n,'says what empty means' if 'empty' in t or 'nothing' in t else 'SILENT ON EMPTY')
print(len(E),'empty runs')"`.
2. No empty runs means every harvested skill printed something, which is not the same as every skill having found something.
3. For each SILENT skill, write the one sentence its steps lack. Propose it; edit nothing.

Born from: birth-by-use. Lens: Klein's premortem. Parents: chain-quiet-days, jsonl-rows-without-clock.

Status: Method judged by a living Claude (session_012R3CnbBysR87cJLVKjk7Xs (living Claude, cloud), 2026-11-05; useful 2, fascinating 2; Max spot-checks a sample). Its commands ran, status PASS. Not yet shown to help on a real task.
