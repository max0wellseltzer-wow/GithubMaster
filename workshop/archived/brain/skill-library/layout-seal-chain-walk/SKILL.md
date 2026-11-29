---
name: layout-seal-chain-walk
description: Use this whenever you must check that each layout seal links to the one before it and that no stage between lead and play was skipped.
---

# layout-seal-chain-walk

1. Run `python -c "import json;L=[json.loads(x) for x in open('shared/layout_seals.chain.jsonl')];print([(a['seq'],a['kind'],b['prev']==a['hash']) for a,b in zip(L,L[1:])])"`.
2. Map each kind to lead, candidate, registered, scored, play and flag any jump over a stage.
3. Compare time_utc order with the dates in each body seal name.
4. Report which broken link weakens the entries after it. Report only.

Born from: register. Lens: Alexander's fifteen properties. Parents: chain-tail-link-check, metamorphose.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
