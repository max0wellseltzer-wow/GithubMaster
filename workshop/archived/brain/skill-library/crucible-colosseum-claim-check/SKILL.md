---
name: crucible-colosseum-claim-check
description: Use this whenever a prompt-colosseum result or a tv-core progress claim needs a check that could make it false, graded S0 to S3, with a null result recorded as a full success of the protocol.
---

# crucible-colosseum-claim-check

1. Quote the last line of brain/ideas/2026-10-31_prompt-colosseum/results.jsonl as the claim, and the D191 line of tv-core/progress.txt as a second claim.
2. Run `python -c "import json,collections; rows=[json.loads(l) for l in open('brain/ideas/2026-10-31_prompt-colosseum/results.jsonl',encoding='utf-8')]; print(collections.Counter((r['arm'],r['got']==r['key']) for r in rows if r['split']=='trap'))"`
3. Keep the claim if edge_adversary answers correctly more often than control on the trap split, restrict it if the split is too small to separate them, and discard it otherwise. A null result is a full success. Grade S0 to S3, where S0 is unchecked and S3 survived a check built to break it.
4. Run `grep -n "OLD_TIER" tv-core/progress.txt` to test the hint-only claim.

Born from: crucible. Lens: Double-entry bookkeeping. Parents: crucible-note-reads-vs-progress, old-tier-claim-crucible.

Status: Method judged by two blind Sonnet judges (useful 2, 3; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.

Run on real work 2026-11-05 (cloud): edge_adversary 9/18 vs control 10/18 on the trap split, claim restricted, S1; progress.txt half not run (HARVEST_2026-11-05.md).
