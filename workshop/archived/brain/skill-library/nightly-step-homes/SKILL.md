---
name: nightly-step-homes
description: Maps each of the 30 step names in data/nightly/NIGHTLY_LOG.jsonl to the file that defines it and flags steps with no home found. Use this whenever you need to know where a nightly step lives.
---

# nightly-step-homes

1. List each distinct step with its run count and exit 1 count using `python -I -c "import json,collections as c;n=c.Counter();e=c.Counter();[(n.update([r['step']]),e.update([r['step']]*(r['exit']==1))) for r in map(json.loads,open('data/nightly/NIGHTLY_LOG.jsonl'))];[print(s,k,e[s]) for s,k in sorted(n.items())]"`.
2. For each name run, for example, `git grep -n -F "update-bars" -- '*.py' '*.bat' '*.ps1'`, preferring the file that lists steps in order.
3. Print step, defining file and line, run count, and exit 1 count.
4. List steps with no file hit.
5. These are the places a fix must be made.

Born from: mechanism-card. Lens: pilot. Parents: beginner-steps, skill-maestro.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 0, 0). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
