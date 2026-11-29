---
name: organism-unclassified-crucible
description: Use this whenever the organism record's class split is quoted, to test it against its own totals.
---

# organism-unclassified-crucible

1. Claims are "UNCLASSIFIED":27 in shared/organism.chain.jsonl and 'D191: fuzz follows the lock to place_real_order' in tv-guard/progress.txt.
2. Run `python -c "import json;b=json.loads(open('shared/organism.chain.jsonl').readline())['body']['by_class'];print(sum(b.values()),b['UNCLASSIFIED'],max(b,key=b.get))"`.
3. Keep at S1 if UNCLASSIFIED leads and exceeds a third. Restrict if it leads below that. Discard at S0 if not.
4. `grep -c place_real_order tv-guard/progress.txt` of 0 discards claim two. Null is full success.

Born from: crucible. Lens: Zhuangzi's skilled butcher. Parents: regime-split, bus-gate-claim-crucible.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
