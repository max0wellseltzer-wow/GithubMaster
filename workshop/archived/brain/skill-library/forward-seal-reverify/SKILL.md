---
name: forward-seal-reverify
description: Recomputes sha256 for each sealed segment named by a SEGMENT row and compares it with the stored value. Use this whenever the forward record is cited as untouched.
---

# forward-seal-reverify

1. Run `python -I -c "import json,hashlib,os,collections as c;d='tv-forward/data/';s=[json.loads(l)['body'] for l in open(d+'forward.chain.jsonl')];print(c.Counter('missing' if not os.path.exists(d+x['sealed']) else 'match' if hashlib.sha256(open(d+x['sealed'],'rb').read()).hexdigest()==x['sha256'] else 'mismatch' for x in s if 'sealed' in x))"` to list each sealed segment and recompute its hash.
2. Read the counts it prints.
3. Treat any mismatch as a finding.
4. Report missing, matching and mismatched counts.

Born from: round-one. Lens: pilot. Parents: content-store, receipt-vault.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 0, 1). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
