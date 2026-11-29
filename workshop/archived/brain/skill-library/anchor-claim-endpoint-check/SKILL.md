---
name: anchor-claim-endpoint-check
description: Use this whenever a daily-anchor entry says the off-PC copy was done, to separate entries that cite the witness check from entries that only state completion, including stand-in ones.
---

# anchor-claim-endpoint-check

1. Run `python -c "import json;[print(r['seq'],r['time_utc'][:10],'witness' in r['body']['evidence'],'stand-in' in r['body']['evidence']) for r in (json.loads(l) for l in open('shared/cadence.chain.jsonl') if l.strip()) if 'evidence' in r['body']]"`.
2. A False in the witness column is a completion claim with no endpoint check behind it.
3. Report those seq numbers. Do not append to the chain.

Born from: birth-by-use. Lens: End-to-end argument. Parents: graveyard-anchor-census, status-honesty.

Status: Method judged by a living Claude (Max, 2026-11-05; useful 2, fascinating 1; Max spot-checks a sample). Its commands ran, status PASS. Not yet shown to help on a real task.
