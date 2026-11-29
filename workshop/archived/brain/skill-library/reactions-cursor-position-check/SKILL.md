---
name: reactions-cursor-position-check
description: Use this whenever data/bus/cursors/reactions.json is trusted as a resume point, to confirm its head hash exists in shared/bus.chain.jsonl and count entries after it.
---

# reactions-cursor-position-check

1. Run `python -c "import json;b=[json.loads(l) for l in open('shared/bus.chain.jsonl',encoding='utf-8')];c=json.load(open('data/bus/cursors/reactions.json'));print(c['n'],len(b),[x['seq'] for x in b if x['hash']==c['head']])"`.
2. An empty list means the cursor points at no known entry.
3. Otherwise entries after that seq are unreacted. The snapshot analogy covers only this pointer, not rebuilding by replay.
4. Append your finding as a new dated line under the previous note. Edit nothing.

Born from: mechanism. Lens: Brainwriting. Parents: bus-chain-population-count, segment-seal-recount.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
