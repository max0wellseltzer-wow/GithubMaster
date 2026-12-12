---
name: failed-seconds-ledger
description: Adds up the seconds spent on exit 1 rows and on real runs in data/nightly/NIGHTLY_LOG.jsonl and ranks failing steps by wasted time. Use this whenever you decide which nightly failure to fix first.
---

# failed-seconds-ledger

1. Run `python -I -c "import json,collections as c;r=[x for x in map(json.loads,open('data/nightly/NIGHTLY_LOG.jsonl')) if not x['dry_run']];f=c.Counter();[f.update({x['step']:x['seconds']}) for x in r if x['exit']==1];print(len(r),sum(x['seconds'] for x in r),sum(f.values()),f.most_common())"` to print real runs, real seconds, failed seconds and steps ranked.
2. Note the single refresh-cache failure on 2026-10-18 took 57,868.9 seconds.
3. Compute each failed step's failure rate over its runs.
4. Say which failures were retried the next night and which were not.

Born from: empty-regions. Lens: pilot. Parents: native-verdict, gradable-acceptance.

Status: Method judged by two blind Sonnet judges (useful 2, 3; fascinating 1, 2). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
