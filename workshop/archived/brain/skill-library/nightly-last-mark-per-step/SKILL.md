---
name: nightly-last-mark-per-step
description: For each step in data/nightly/NIGHTLY_LOG.jsonl gives last success, last failure and age so the next worker knows where to start. Use this whenever you pick up the nightly job.
---

# nightly-last-mark-per-step

1. Print each step's last real success and last exit 1 with `python -I -c "import json;R=[json.loads(l) for l in open('data/nightly/NIGHTLY_LOG.jsonl')];[print(s,max([r['at'] for r in R if r['step']==s and r['exit']==0 and not r['dry_run']] or ['none']),max([r['at'] for r in R if r['step']==s and r['exit']==1] or ['none'])) for s in sorted({r['step'] for r in R})]"`.
2. Age in days is 2026-11-01 minus each success date.
3. List steps seen earlier but absent from the 25 steps on 10-31.
4. Flag every step as not run since 10-31.

Born from: lens-verbalized. Lens: pilot. Parents: skill-maestro, next-decider-pick.

Status: Method judged by two blind Sonnet judges (useful 3, 2; fascinating 0, 0). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
