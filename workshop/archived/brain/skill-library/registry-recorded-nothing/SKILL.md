---
name: registry-recorded-nothing
description: Lists what a RUN row in shared/registry.chain.jsonl never says (duration, session, operator, commit) and counts the rows where the one slot that exists is empty. Use this whenever you try to answer a who or how long question from the registry.
---

# registry-recorded-nothing

1. Print the key set with `python -I -c "import json;k=set();[k.update(r['body'],r['body'].get('fingerprint',{})) for r in map(json.loads,open('shared/registry.chain.jsonl',encoding='utf-8'))];print(sorted(k))"` and name which of start time, duration, session id, host, operator and commit are absent.
2. Count rows where fingerprint.git_commit is null (155), per project and per day.
3. Count PARTIAL rows whose details.kind is missing (15 of 27); they carry no reason field.
4. Write the table of holes, then stop.

Born from: negative-space. Lens: pilot. Parents: chain-query, long-job.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
