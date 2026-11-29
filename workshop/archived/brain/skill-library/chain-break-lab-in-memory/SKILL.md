---
name: chain-break-lab-in-memory
description: Use this whenever a hash-chained playbook is trusted. It applies three breaks in memory and reports which a link check misses and a rehash catches.
---

# chain-break-lab-in-memory

1. Run `python -c "import json,hashlib as H;L=[json.loads(l) for l in open('shared/playbooks/monthly-honesty-cycle.chain.jsonl')];h=lambda r:H.sha256(json.dumps({k:v for k,v in r.items() if k!='hash'},sort_keys=True,separators=(',',':')).encode()).hexdigest();L[2]['body']['intent']='x';print('edit caught by rehash',h(L[2])!=L[2]['hash'],'by prev link',L[3]['prev']!=L[2]['hash']);print('drop caught',L[3]['prev']!=L[1]['hash'],'swap caught',L[2]['prev']!=L[0]['hash'])"`.
2. Write nothing to disk.
3. Report any break only rehash catches.

Born from: break-lab. Parents: chain-tail-link-check, chain-link-crucible.

Status: Read and kept by a living Claude (useful 2, fascinating 2): breaks a copy of a hash chain three ways in memory and reports which break the link check misses; tests the checker, not the chain. Commands checked, status PASS. Not yet shown to help on a real task.
