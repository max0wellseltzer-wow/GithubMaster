---
name: failed-step-census
description: Counts which command inside each failed check row of shared/registry.chain.jsonl broke (ruff, mypy or pytest), per project. Use this whenever you need to know what the 100 red checks were actually red about.
---

# failed-step-census

1. Run `python -I -c "import json,collections;c=collections.Counter();[c.update([(b.get('project'),next(s['cmd'].split()[0] for s in b['details']['steps'] if s['returncode']!=0))]) for b in (json.loads(l)['body'] for l in open('shared/registry.chain.jsonl',encoding='utf-8')) if b['details'].get('kind')=='check' and any(s['returncode']!=0 for s in b['details']['steps'])];[print(k,n) for k,n in sorted(c.items(),key=str)]"`.
2. This takes the first nonzero returncode step per check row and its tool name.
3. Print the project by failing tool table and compare with registry totals: tv-screener 35, tv-core 21, tv-harvest 16, tv-tests 15.
4. List projects whose failures are all one tool. Write no judgments about cause.

Born from: empty-regions. Lens: pilot. Parents: chain-query, long-check-economy.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
