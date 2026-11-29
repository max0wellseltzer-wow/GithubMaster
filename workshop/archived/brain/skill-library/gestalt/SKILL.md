---
name: gestalt
description: Groups items or series points by proximity, similarity and continuity and reports the wholes that emerge under each grouping law and where the laws agree. Use this whenever Max looks at a list of strategies or a chart and wants to see which parts read as one group. Pairs with gravity-cluster, k-means, label-blind and pov-core.
---

# gestalt

A SENSE lens of the point-of-view family (engine: pov-core). The eye groups things before it reasons about them, by three Gestalt laws. This lens applies each law separately and then reports the WHOLES the laws agree on. For items (numeric columns z-scored): proximity = single-link groups, similarity = the same above/below-mean sign profile, continuity = neighbours along the composite order without a big gap. For a series: value bands, move-direction groups and the strokes (maximal same-direction runs) of the line.

## The tool (ships with this skill)

```
python gestalt.py --selftest
python gestalt.py <items.json|series file> [--json]
```
```python
from gestalt import apply
apply("strategies.json")["stats"]["loners"]
```
Example: `WHOLE: trend and carry hold together under 2 laws (continuity, proximity)`

## Uses and limits

- Thresholds are relative (1.5x median nearest-neighbour distance, 3x median gap), so every input gets some groups. Read the wholes, not the single-law groups.
- Columns are equally weighted after z-scoring. A column that does not matter still pulls items apart.
- Series similarity is just counts of up, down and flat moves. The strokes carry the shape.
