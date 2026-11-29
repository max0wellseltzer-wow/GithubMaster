---
name: forecast-open-marks
description: Lists forecasts whose y is still 0 and states what that 0 cannot mean, since all six were stamped within two seconds. Use this whenever a worker picks up the ladder and needs to know which questions lack an outcome.
---

# forecast-open-marks

1. Run `python -c "import json;r=[json.loads(l) for l in open('brain/ideas/2026-11-01_ladder/forecasts.jsonl')];print(len(r),sum(x['y'] for x in r),min(x['at'] for x in r),max(x['at'] for x in r),sum((x['p']-x['y'])**2 for x in r)/len(r));[print(x['id'],x['p'],x['q'][:60]) for x in r if x['y']==0]"`.
2. A y of 0 cannot separate unresolved from resolved no, and the stamps leave no time for any resolution.
3. Label the score as hypothetical, as if every 0 were final.
4. Report the open ids as the trace for the next worker. Edit nothing.

Born from: birth-by-use. Lens: Stigmergy. Parents: skill-maestro, time-semantics-contract.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
