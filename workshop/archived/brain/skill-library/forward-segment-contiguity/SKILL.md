---
name: forward-segment-contiguity
description: Checks that sealed segments tile the sequence with no gap or overlap using first and n. Use this whenever segment rows are used as an index of the forward record.
---

# forward-segment-contiguity

1. Extract first, n and head from each SEGMENT row, meaning rows whose body has `sealed`.
2. Check that each next first equals the previous first plus n, and print the end of the last segment, with `python -c "import json; r=[json.loads(l)['body'] for l in open('tv-forward/data/forward.chain.jsonl',encoding='utf-8')]; s=[b for b in r if 'sealed' in b]; print(len(s), s[-1]['first']+s[-1]['n'], [(a['first']+a['n'],b['first']) for a,b in zip(s,s[1:]) if a['first']+a['n']!=b['first']])"`.
3. Check that the live part starts where the last segment ends.
4. Print any gap or overlap with the seq numbers and the residual.

Born from: round-one. Lens: pilot. Parents: sprt-sequential, walk-forward-split.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 0, 1). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
