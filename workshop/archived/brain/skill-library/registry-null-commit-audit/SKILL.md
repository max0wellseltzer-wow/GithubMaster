---
name: registry-null-commit-audit
description: Finds registry receipts whose fingerprint git_commit is null and caps their evidence grade. Use this whenever a green receipt is cited as proof of a particular commit.
---

# registry-null-commit-audit

1. Count null versus sha anchors from the repo root with `python -I -c "import json,collections as c;print(c.Counter('null' if (json.loads(l)['body'].get('fingerprint') or {}).get('git_commit') is None else 'sha' for l in open('shared/registry.chain.jsonl',encoding='utf-8')))"`.
2. Label null rows unanchored: no commit ties them, so they are at most S2.
3. For sha rows, run git cat-file -e on each sha and count those missing locally.
4. Report the three counts and the one cheap decider that would anchor the null rows.

Born from: round-one. Lens: pilot. Parents: card-build-receipt, precommit-bundle.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
