---
name: constant-fields-in-signals
description: Counts distinct values of each field in the 15,458 SIGNAL rows of tv-forward/data/forward.chain.jsonl to show which fields only restate one value. Use this whenever you plan to shrink or index the forward chain.
---

# constant-fields-in-signals

1. Run `python -I -c "import json,collections as c;R=[b['row'] for b in (json.loads(l).get('body',{}) for l in open('tv-forward/data/forward.chain.jsonl') if 'SIGNAL' in l) if 'row' in b];print(len(R));[print(k,len(c.Counter(r.get(k) for r in R)),c.Counter(r.get(k) for r in R).most_common(1)[0]) for k in R[0]]"`. It prints the SIGNAL row count, then each key's distinct count and top value with its count.
2. Divide each top count by the row count to get its share.
3. bars_ago is empty on 15,037 rows. Show it as mostly blank.
4. List fields with one value across all rows. Report only; the chain stays append-only.

Born from: birth-by-use. Lens: pilot. Parents: chain-query, restart-supersede-chain.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
