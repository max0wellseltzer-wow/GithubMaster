---
name: fascination-chain-links
description: Use this whenever the fascination chain is checked for commitments that cite entries it does not contain, since an unresolved prev link is a place where the chain disagrees with its own record.
---

# fascination-chain-links

1. Read shared/fascination.chain.jsonl line by line, keeping each hash and prev value.
2. Ask which commitment contradicts the chain's own definition. Each prev must name an earlier hash.
3. Run from the repo root: `python -c "import json;L=[json.loads(l) for l in open('shared/fascination.chain.jsonl',encoding='utf-8')];H={x['hash'] for x in L};print(len(L),sum(1 for x in L[1:] if x['prev'] not in H))"`
4. Report the entry count and unresolved links. Each unresolved link seeds one skill to write later. Do not edit the chain.

Born from: register. Lens: Socratic elenchus. Parents: chain-tail-link-check, chain-fork-guard.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
