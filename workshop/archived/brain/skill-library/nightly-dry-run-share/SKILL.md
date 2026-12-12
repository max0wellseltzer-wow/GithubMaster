---
name: nightly-dry-run-share
description: Reports what share of nightly steps ran as dry runs and which steps have never run for real. Use this whenever nightly is said to be working.
---

# nightly-dry-run-share

1. Run `python -I -c "import json;s={};[s.setdefault(r['step'],[]).append(r) for r in map(json.loads,open('data/nightly/NIGHTLY_LOG.jsonl'))];[print(k,len(v),sum(r['dry_run'] for r in v),max([r['at'] for r in v if not r['dry_run']],default='NOT-RAN')) for k,v in sorted(s.items())]"` to print each step, its rows, its dry runs, and its latest real run.
2. Mark steps printing NOT-RAN, where every row has dry_run true.
3. Report the latest real run per step with its date.
4. Do not call a step working from a dry run.

Born from: round-one. Lens: pilot. Parents: scheduled-run-forensics, pulse-census.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
