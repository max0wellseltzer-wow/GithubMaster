---
name: chain-ingredient-credit
description: Distils candidate ingredients from the fascination chain's entry kinds and checks whether credit goes to early or late entries. Use this whenever new lenses or metrics are born from a log and need a blind test.
---

# chain-ingredient-credit

1. Run `python -c 'import json,collections;print(collections.Counter(json.loads(l)["body"].get("kind") for l in open("shared/fascination.chain.jsonl")))'` to tally body kinds.
2. Run `grep -c -i -E 'killed|kept' shared/fascination.chain.jsonl` to see whether outcomes are recorded.
3. For each kind, draft one candidate lens, operator, mechanism, metric or harness, citing a seq number. Label it hypothesis until a blind test.
4. Name any ingredient whose credit would flip if late entries counted equally with early ones. Report only.

Born from: register. Lens: Vineyard workers (Matthew 20). Parents: fascination-chain-premortem-gap, move-log-offset-entries.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
