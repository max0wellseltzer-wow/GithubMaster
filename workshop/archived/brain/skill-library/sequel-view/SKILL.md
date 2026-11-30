---
name: sequel-view
description: Walks past a plan's last step and lists the second-order consequences of each step by verb class plus the artifacts the plan produces but never consumes. Use this whenever Max has a step list and asks what happens after it is done. Pairs with abort-modes, cascade and pov-core.
---

# sequel-view

A **time** lens that looks past the end. A plan usually stops at "done". This lens writes the sequel: what each step sets off after the plan is finished, and which outputs are left behind with nobody to consume them.

## The tool (ships with this skill)

`sequel_view.py`: pure stdlib on top of pov-core. Selftest 7/7.

```
python sequel_view.py <plan file | "- step\n- step"> [--kind plan] [--json]
python sequel_view.py --selftest
from sequel_view import apply; apply(["delete the old cache", "rebuild the cache", "tell Max"])
```

Example (pov-core probe plan):

```
[sequel-view] (plan) 6 steps -> 12 second-order effects, 2 one-way step(s), 6 artifact(s) with no consumer: bars, cache, screener, record, main, result
  - after step 1 (download stock bars) -> stock bars starts going stale the moment it lands and needs a refresh schedule
```

Each step's first word is its verb. The verb's class carries two second-order effects, filled in with the step's object. The classes are fetch, build, run, land, tell, delete, schedule and money. An unknown verb gets a "new baseline" effect. An object noun that no later step names counts as an artifact with no consumer. The `irreversible` stat counts land, delete and tell steps.

## Uses and limits

- The verb-to-effect table is a fixed heuristic and does not know what your system does. Read each effect as a question to check, not a forecast.
- Artifact tracing matches the last content word of each step, so implicit consumption ("rebuild the cache" reads the bars) is not seen.
- For rollback plans per phase, use abort-modes. For dependency fan-out, use cascade.
