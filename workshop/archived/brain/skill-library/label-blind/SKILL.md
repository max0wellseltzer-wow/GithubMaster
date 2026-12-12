---
name: label-blind
description: Drops item names and labels, clusters items on numeric attributes alone and scores how well the given labels match the clusters with purity and the Rand index. Use this whenever Max groups strategies or skills by name and wants to see if the numbers agree. Pairs with k-means, gravity-cluster, rank-lens and pov-core.
---

# label-blind

An OBLITERATE lens of the point-of-view family (engine: pov-core). Names and labels are hidden. Items are clustered on their z-scored numbers only, using k-means with farthest-first seeds. Then the labels come back and are scored against the clusters with purity and the Rand index. Each item whose numbers sit with another label's majority is named as a misfit.

## The tool (ships with this skill)

```
python label_blind.py --selftest
python label_blind.py <items.json|table.csv> [--opt label=family --opt k=2] [--json]
```
```python
from label_blind import apply
v = apply(rows, label="family"); v["stats"]["purity"], v["stats"]["rand"], v["stats"]["misfits"]
```
Label source: `label=` column, else the second text column, else the name's prefix before `-` or `_`. The default k is the number of distinct labels.

Example: `[label-blind] (items) blind to names, 2 clusters on 3 attributes; labels match with purity 0.40 and Rand 0.60`

## Uses and limits

- k-means on a handful of items is fragile. Purity on 5 items moves a lot with one item.
- All numeric columns get equal weight after z-scoring. Drop columns you do not trust first.
- When every label is unique (as with plain names), there is nothing to match. The clusters then show groups the names never declared.
- Strategy groupings are paper-only.
