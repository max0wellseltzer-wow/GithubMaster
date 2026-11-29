---
name: relation-carry-check
description: Caged to relations only, it strips names from the fascination chain and tv-forward progress log and keeps what carries over. The kind summary is banned. Use this whenever the two logs seem alike.
---

# relation-carry-check

1. Run `python -c "import json,collections as c;print(c.Counter(json.loads(x)['body'].get('kind') for x in open('shared/fascination.chain.jsonl')))"`.
2. Run `grep -c "^2026-" tv-forward/progress.txt` for dated entries.
3. Delete every noun. Keep only relations such as precedes, supersedes, is proven by.
4. Report the relations both files hold, and the ones only one holds.

Born from: cagewright. Lens: Gentner structure mapping. Parents: chain-query, chain-fork-guard.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
