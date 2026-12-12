---
name: pseudo-session-cut
description: Cuts tv-guard/data/session.chain.jsonl into runs at gaps over 30 minutes since it records no session id, then gives calls and tool mix per run. Use this whenever you need work per session from the guard log.
---

# pseudo-session-cut

1. Print the run count and the five longest gaps in hours with `python -I -c "import json,datetime as D;t=[D.datetime.fromisoformat(json.loads(l)['time_utc'].replace('Z','+00:00')) for l in open('tv-guard/data/session.chain.jsonl',encoding='utf-8') if 'time_utc' in l];g=sorted(((b-a).total_seconds()/3600 for a,b in zip(t,t[1:])),reverse=True);print(sum(x>0.5 for x in g)+1,[round(x,1) for x in g[:5]])"`.
2. For each run, count calls, minutes spanned and body.tool mix.
3. Cross tool by run size band.
4. List the empty cells, and note that parallel tabs may merge runs.

Born from: mechanism-card. Lens: pilot. Parents: predict-then-run, chain-query.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
