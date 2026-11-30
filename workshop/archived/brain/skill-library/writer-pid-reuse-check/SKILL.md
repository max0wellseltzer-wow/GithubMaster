---
name: writer-pid-reuse-check
description: Checks whether one pid recurs across hosts or distant dates in the writer chain, which would break pid as an identity. Use this whenever a claim is attributed to a process by pid alone.
---

# writer-pid-reuse-check

1. Extract host, pid and time_utc from shared/writer.chain.jsonl.
2. Group by pid and flag any on more than one host or date: `python -I -c "import json,collections as c;g=c.defaultdict(lambda:[set(),set()]);[(g[d['body']['pid']][0].add(d['body'].get('host')),g[d['body']['pid']][1].add(str(d.get('time_utc') or d['body'].get('time_utc'))[:10])) for d in map(json.loads,open('shared/writer.chain.jsonl',encoding='utf-8')) if 'pid' in d['body']];print([(p,sorted(h),sorted(t)) for p,(h,t) in g.items() if len(h)>1 or len(t)>1])"`.
3. Check the standard name, pid reuse on Windows, before calling it new.
4. State that pid plus host plus date is the weakest tuple that still separates sessions.

Born from: round-one. Lens: pilot. Parents: process-owner-map, check-under-concurrent-writers.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 1, 2). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
