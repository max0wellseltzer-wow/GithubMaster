---
name: edge-of-map
description: Summarize only the extreme deciles of a series or item set and compare that story with the central 80 percent (share of net move, clustering, which items own the edges). Use this whenever Max sees an average and wants to know whether the tails tell a different story. Pairs with evt-tail, spotlight and drawdown-stats.
---

# edge-of-map

A **focus** lens that points at the edges and away from the centre.

- **Series:** it takes the step changes and splits them into a low decile, the central 80 percent and a high decile. It reports the share of all movement the edges carry, the net move of the edges against the net move of the centre (and whether they DISAGREE), and whether the edge steps cluster in time.
- **Items or table:** for each numeric field it names which items sit at the low and high edges. It measures how far the edges pull the average off the centre (in sd units) and counts which items own the edges across fields.

## The tool (ships with this skill)

```
python edge_of_map.py <series|items.json|table.csv> [--opt q=0.1] [--json]
python edge_of_map.py --selftest
```

```python
from edge_of_map import apply
v = apply([100, 101.2, 100.8, 102.5, 98.2, 99.1, 101.9])   # or a list of dicts
```

Example summary: `the edges say down (-3.3), the centre says up (+13.1); the stories DISAGREE; net total +9.8`

## Uses and limits

- With fewer than about 20 points, each edge is a single point, so read the result as anecdote rather than statistics.
- It does not test significance. Pair it with evt-tail or bootstrap-ci for that.
- Paper-only: describing the tails of a price series is not a trading signal.
