---
name: nightly-seconds-share
description: Ranks nightly steps by share of real seconds in data/nightly/NIGHTLY_LOG.jsonl and shows how little most steps cost. Use this whenever someone proposes a new nightly saver or step.
---

# nightly-seconds-share

1. Rank steps by real seconds and share with `python -I -c "import json,collections as c;s=c.Counter();[s.update({r['step']:r['seconds']}) for r in map(json.loads,open('data/nightly/NIGHTLY_LOG.jsonl')) if not r['dry_run']];T=sum(s.values());print(*[(k,round(v),round(100*v/T,2)) for k,v in s.most_common()],sep='\n')"`.
2. Add running share down that list; refresh-cache and update-bars dominate.
3. Pick out the steps under 60 total seconds: health-check, charge-screens, buyable-list.
4. A new saver must save more seconds than its own cost.

Born from: max-wish. Lens: pilot. Parents: skill-maestro, beginner-steps.

Status: Method judged by two blind Sonnet judges (useful 3, 3; fascinating 1, 2). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
