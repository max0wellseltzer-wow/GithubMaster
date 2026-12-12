---
name: readbacks-chain-survival-count
description: Counts rows by kind in shared/readbacks.chain.jsonl and how many prev links match, then asks tv-ledger what it records of replaced rules. Use this whenever a chain's survivors are cited without a count.
---

# readbacks-chain-survival-count

1. Run `python -c "import json;r=[json.loads(l) for l in open('shared/readbacks.chain.jsonl',encoding='utf-8')];print(len(r),{k:[x['kind'] for x in r].count(k) for k in {x['kind'] for x in r}},sum(1 for a,b in zip(r,r[1:]) if b['prev']==a['hash']))"`.
2. Fifteen matching links among 16 rows means an unbroken chain. Fewer means rows died.
3. Run `grep -c 'repair' tv-ledger/progress.txt` to see whether replaced rows are recorded.
4. When a later instruction replaces an earlier one, quote both side by side in the reply.

Born from: evo. Lens: Eilu v'eilu. Parents: bus-chain-population-count, catalog-readback-record.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
