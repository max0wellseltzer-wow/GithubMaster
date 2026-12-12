---
name: local-contrast
description: Flag points that stand out from their LOCAL neighborhood (a sliding-window z-score), catching anomalies a global threshold misses - a spike riding a trend, an outlier that's normal in the overall range but wrong next to its neighbors. Use this whenever Max wants local anomaly/outlier detection, to find spikes on a trending or drifting baseline, break through "camouflage" where a global check is fooled, or asks "what's odd compared to what's around it?". Pairs with immune-memory and erosion.
---

# local-contrast

Camouflage defeats global vision but not a local edge: a patch gives itself away by not matching what's right around it. Global statistics miss this - a value can sit comfortably in the overall range yet be glaringly wrong next to its neighbors (a spike on a ramp, an outlier within a trend). This scores each point against a sliding LOCAL window, so it catches the locally-anomalous that a global z-score hides, and it leaves a smooth trend alone (the local window detrends it for free).

## The tool (ships with this skill)

`local_contrast.py` - pure stdlib, deterministic, selftest 6/6:

```
from local_contrast import anomalies
anomalies(series, window=5, z=3.0)   # -> [(index, local_zscore), ...]
python local_contrast.py --selftest
```

- Each point is scored against its `window` neighbors on each side; a deviation of `z` local sds flags it. A smooth ramp produces no anomalies; a spike - even one riding a trend - is caught.

## local-contrast vs immune-memory

Both find anomalies, against different baselines. `local-contrast` compares a point to its LOCAL neighborhood (great for spikes on trends, drifting baselines, anything where "normal" moves slowly). `immune-memory` compares to a learned GLOBAL "self" range and remembers past antigens. Use local-contrast when the baseline isn't constant; use immune-memory when there's a stable normal and you care about novel-vs-recurring. `erosion` is the complementary question of a slow drift in the baseline itself.
