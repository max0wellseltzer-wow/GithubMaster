---
name: chain-link-crucible
description: Runs a crucible on the registry chain and the build log. Use this whenever a chain claim needs a check that could fail.
---

# chain-link-crucible

1. Claim A, from shared/registry.chain.jsonl: each line holds seq, prev and hash, so 3491 lines form one chain. Claim B, from tv-forward/progress.txt: "Session 0: starter skeleton (one smoke test)."
2. Run `python -c "import json;r=[json.loads(l) for l in open('shared/registry.chain.jsonl',encoding='utf-8')];print(len(r),sum(b['prev']!=a['hash'] for a,b in zip(r,r[1:])),sum(x['seq']!=r[0]['seq']+i for i,x in enumerate(r)))"`.
3. Two zeros keep A. A few breaks restrict it to the lines before the first. Many discard it. Grade S0 to S3; a null result is a full success.
4. Check B with `head -1 tv-forward/progress.txt`.

Born from: crucible. Lens: Alexander's fifteen properties. Parents: crucible-note-reads-vs-progress, chain-query.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
