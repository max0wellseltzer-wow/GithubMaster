---
name: actions-fetch-age
description: States how old data/stocks/ACTIONS.jsonl is, since all 416,414 rows were fetched on 2026-10-11 and the newest event is 2026-10-09. Use this whenever you rely on it for an up-to-date action.
---

# actions-fetch-age

1. Run `python -I -c "import json,datetime as t;r=[json.loads(l) for l in open('data/stocks/ACTIONS.jsonl')];u={x['utc'][:10] for x in r};print(sorted(u),max(x['date'] for x in r if x['date']),(t.date.today()-t.date.fromisoformat(max(u))).days)"` to print the fetch dates, the newest date and the age in days.
2. State that last number as today minus the fetch date.
3. Count rows per year for five years and per month of 2026, to see whether the last month looks thin.
4. List symbols whose newest action is over a year old; do not say dead or quiet.

Born from: birth-by-use. Lens: pilot. Parents: juvenile-form, feed-revision-rate.

Status: Method judged by a living Claude (Max, 2026-11-05; useful 2, fascinating 0; Max spot-checks a sample). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
