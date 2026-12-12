---
name: last-green-lookup
description: Finds, for each project, the last passing check row before each failed check in shared/registry.chain.jsonl and what changed between them. Use this whenever a check goes red and you need to know what still stands.
---

# last-green-lookup

1. Run `python -I -c "import json;b=[json.loads(l)['body'] for l in open('shared/registry.chain.jsonl',encoding='utf-8') if l.strip()];c=[x for x in b if x['details'].get('kind')=='check'];print(len(c),sum(any(s.get('returncode',0)!=0 for s in x['details'].get('steps',[])) for x in c))"`. It should print 746 checks and 100 flagged.
2. For each flagged row find the same project's nearest earlier and later OK rows. Print both times and the gap in hours.
3. Compare fingerprint.packages_sha256 between the pair and note git_commit. Where it is null, say "no commit named".
4. Report only. Do not rerun any check.

Born from: birth-by-use. Lens: pilot. Parents: land-a-change, chain-query.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
