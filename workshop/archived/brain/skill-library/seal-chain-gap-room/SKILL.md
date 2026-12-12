---
name: seal-chain-gap-room
description: Verifies the forward seal chain links and lists as_of dates with no seal, the gaps where a seal is absent. Use this whenever a screen is said to be sealed daily.
---

# seal-chain-gap-room

1. Run `python -c "import json;r=[json.loads(l) for l in open('data/forward/seals.chain.jsonl')];print(len(r),sum(1 for a,b in zip(r,r[1:]) if b['prev']!=a['hash']),[x['seq'] for x in r][:3])"` for rows, broken prev links and first seq values.
2. Run `grep -o '"screen":"[a-z_]*"' data/forward/seals.chain.jsonl | sort | uniq -c` for seals per screen.
3. Run `grep -o '"as_of":"[0-9-]*"' data/forward/seals.chain.jsonl | sort | uniq -c` and name dates with no seal.
4. Report the gaps only.

Born from: free-play. Lens: Tzimtzum. Parents: forward-seal-reverify, chain-tail-link-check.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
