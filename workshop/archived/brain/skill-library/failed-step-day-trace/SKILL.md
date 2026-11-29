---
name: failed-step-day-trace
description: For each exit 1 row in data/nightly/NIGHTLY_LOG.jsonl lists what ran before it that day and when the same step next succeeded. Use this whenever a nightly step fails and you want the path back.
---

# failed-step-day-trace

1. Run `python -I -c "import json;r=[json.loads(l) for l in open('data/nightly/NIGHTLY_LOG.jsonl',encoding='utf-8')];[print(f['at'][:10],f['step'],[(x['step'],x['seconds']) for x in r[:i] if x['at'][:10]==f['at'][:10]],next((n['at'][:10] for n in r[i+1:] if n['step']==f['step'] and n['exit']==0),'no later success')) for i,f in enumerate(r) if f['exit']==1]"`.
2. Check that it printed 8 failed rows, each with the earlier steps that day and their seconds.
3. Subtract each failure date from its next success date to get the days between.
4. Report any step marked no later success. Do not rerun anything.

Born from: birth-by-use. Lens: pilot. Parents: vacuous-success-audit, skill-compose.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 0, 1). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
