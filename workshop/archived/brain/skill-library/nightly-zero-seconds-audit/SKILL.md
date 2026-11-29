---
name: nightly-zero-seconds-audit
description: Lists steps logged with zero seconds and exit zero and asks whether they did any work. Use this whenever an exit code is used as proof of work done.
---

# nightly-zero-seconds-audit

1. Run `python -I -c "import json,collections as c;print(c.Counter((x['step'],x['dry_run']) for x in map(json.loads,open('data/nightly/NIGHTLY_LOG.jsonl')) if x['seconds']==0.0 and x['exit']==0))"` to count zero-second exit-zero rows by step and dry_run.
2. Split the counts into dry_run true and false.
3. For the false ones, check the step's output file mtime with ls -l.
4. Report which zero-second steps have independent evidence of work.

Born from: round-one. Lens: pilot. Parents: open-steps-sweep, vacuous-success-audit.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
