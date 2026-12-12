---
name: block-then-retry-pairs
description: Pairs each BLOCK row in tv-guard/data/session.chain.jsonl with the next call, showing whether the caller changed course or tried again unchanged. Use this whenever you want to see how blocks get repaired.
---

# block-then-retry-pairs

1. Read the BLOCK rows (exit_code 2) of tv-guard/data/session.chain.jsonl and pair each with the next row.
2. Mark "same" when summary_sha256 matches, "changed" when only tool matches, else "other tool".
3. Count marks per reason with `python -I -c "import json,collections as c;o=lambda:(json.loads(l)['body'] for l in open('tv-guard/data/session.chain.jsonl',encoding='utf-8'));g=o();next(g);print(c.Counter((x['reason'][:30],'same' if x.get('summary_sha256')==y.get('summary_sha256') else 'changed' if x.get('tool')==y.get('tool') else 'other tool') for x,y in zip(o(),g) if x['exit_code']==2))"`. List the 7 canary rows apart.
4. Show ten changed pairs, 80 characters each, skipping secret_rule rows.

Born from: lens-verbalized. Lens: pilot. Parents: markov-chain, blockchain-decisions.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
