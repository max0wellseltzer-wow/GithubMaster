---
name: agent-actions-loss-rehearsal
description: Use this whenever the empty agent action chain must be treated as a rehearsed loss, listing what the writer chain would still record and keeping weakly supported hypotheses labeled as weak.
---

# agent-actions-loss-rehearsal

1. Confirm the baseline with `wc -c shared/agent_actions.chain.jsonl`, which should print 0 for the empty file.
2. Rehearse the loss by counting writer rows that name an actor: `python -c "import json; rows=[json.loads(l) for l in open('shared/writer.chain.jsonl',encoding='utf-8')]; print(sum('by' in r['body'] for r in rows), len(rows))"`
3. Keep each remaining actor as a labeled [weak] hypothesis when it has only one supporting row, rather than dropping it.
4. Report which actions lack an actor row, since the writer chain cannot recover them, and state any restore as a plan only. Say whether the labeling rule is the only real work here.

Born from: mechanism. Lens: Premeditatio malorum. Parents: findings-loss-rehearsal, ledger-loss-rehearsal.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
