---
name: grade-evidence-kind
description: Sorts the evidence text of each GRADE row in shared/fascination.chain.jsonl by how the grade was known (test result, commit, or assertion only). Use this whenever you need to trust a KEEP verdict.
---

# grade-evidence-kind

1. Read the 21 GRADE rows of shared/fascination.chain.jsonl and their body.evidence text.
2. Tag "pending" for pending or not yet, "committed" for a hash, "ran" for a test or number, else "said".
3. Print counts by tag and verdict: `python -I -c "import json,re,collections as c;B=[json.loads(l)['body'] for l in open('shared/fascination.chain.jsonl',encoding='utf-8')];G=[b for b in B if str(b.get('kind')).lower()=='grade'];t=lambda e:'pending' if 'pending' in e or 'not yet' in e else 'committed' if re.search('[0-9a-f]{7,40}',e) else 'ran' if re.search('[0-9]|test|pass',e) else 'said';print(len(G),c.Counter((t(str(b.get('evidence'))),b.get('verdict')) for b in G))"`.
4. List KEEP rows tagged pending or said; they are the least supported.

Born from: lens-verbalized. Lens: pilot. Parents: fascination-graveyard, unreleased-claim-test.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 1, 2). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
