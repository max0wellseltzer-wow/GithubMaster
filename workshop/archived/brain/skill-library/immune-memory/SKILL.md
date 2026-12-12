---
name: immune-memory
description: Anomaly detection that learns a 'self' range, flags outliers as 'non-self' antigens, and REMEMBERS the antigens it has seen so a repeat is recognized as known rather than re-decided. Use this whenever Max wants to detect anomalies/outliers with a learned baseline, distinguish normal from abnormal values, track recurring vs novel anomalies, or asks to "flag anything unusual and remember what we've already flagged". Pairs with second-source and doubt-mind.
---

# immune-memory

The immune system does three things worth stealing: it learns what "self" looks like and tolerates it, it flags sufficiently non-self material as an antigen, and - the clever part - it REMEMBERS antigens, so a second exposure is recognized instantly instead of being re-evaluated from scratch. That is exactly the behavior of a good anomaly detector with memory: tolerate the normal range, flag outliers as novel, and recognize a repeat offender as already-seen.

## The tool (ships with this skill)

`immune_memory.py` - pure stdlib, deterministic, selftest 6/6:

```
from immune_memory import Immune
im = Immune(tolerance_sds=3.0).learn_self(normal_samples)
im.expose(x)    # -> {verdict: "self" | "novel-antigen" | "known-antigen", remembered}
python immune_memory.py --selftest
```

- **learn_self** sets the tolerated band (mean +/- `tolerance_sds` * sd of the normal samples).
- **expose** returns `self` (inside tolerance), `novel-antigen` (a new outlier, now remembered), or `known-antigen` (an outlier matching one seen before).

## Where it fits

Monitoring a metric stream for anomalies where you care about NEW vs RECURRING (a novel antigen deserves an alert; a known one you've already triaged may just need a count); flagging unusual inputs while tolerating the normal range; building up a memory of known-bad signatures over a run. The v1 is 1-D numeric (widen the distance for richer features). Treat a novel antigen as a lead to verify, not a confirmed problem - corroborate with an independent view (`second-source`) and the usual self-doubt (`doubt-mind`) before acting.
