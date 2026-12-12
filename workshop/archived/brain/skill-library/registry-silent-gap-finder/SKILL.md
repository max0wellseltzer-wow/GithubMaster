---
name: registry-silent-gap-finder
description: Lists the longest stretches of time_utc with no registry receipt and compares them with days work was known to happen. Use this whenever Max asks whether checks stopped running without anyone noticing.
---

# registry-silent-gap-finder

1. List the ten longest gaps with `grep -o '"time_utc":"[^"]*"' shared/registry.chain.jsonl | cut -d'"' -f4 | sort | python -I -c "import sys,datetime as d;t=[d.datetime.fromisoformat(x.strip()[:19]) for x in sys.stdin];[print(*g) for g in sorted(((b-a,a,b) for a,b in zip(t,t[1:])),reverse=True)[:10]]"`.
2. Run git log --since and --until on each gap.
3. Mark each gap ACTIVE-UNRECORDED or QUIET.
4. Report both counts and the commits inside each gap.

Born from: round-one. Lens: pilot. Parents: card-build-receipt, event-time.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
