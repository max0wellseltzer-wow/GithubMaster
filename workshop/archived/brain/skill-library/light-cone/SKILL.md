---
name: light-cone
description: Prove a value only used what existed by its time - a causality probe for any indicator, feature or smoother (rewrite the future after a cut point and require every earlier output to stay identical; catches centred averages, full-sample z-scores, forward fills from the future) plus a record-level audit that every derived value's inputs were available at its timestamp minus a publication lag, naming each input used early and by how much. Use this whenever Max or a session writes or changes an indicator, feature, signal, label or data pipeline, suspects look-ahead or hindsight, sees a backtest that looks too good, or adds a field computed from other fields with timestamps. Pairs with walk-forward-split, time-semantics-contract, ewma-vol, triple-barrier and schema-contract.
---

# light-cone

In physics, nothing outside an event's past light cone can affect it. In a pipeline, the value for time t may only use inputs that existed by t. Look-ahead is the commonest way a backtest lies, and most tools here prove their own causality one at a time. This skill proves it for anything.

## The tool (ships with this skill)

`lightcone.py` - pure stdlib, selftest 7/7:

```
from lightcone import probe, audit
probe(my_indicator, prices)                 # {causal, violations:[{cut, first_changed_index}], cuts}
audit(values, available_at, lag=0)          # values = [{id, t, inputs:[...]}]
```

- `probe` works on any function from a list to a same-length list. In the selftest, a trailing average and an EWMA pass. A centred moving average fails just before the cut, and a full-sample z-score fails at index 0.
- `audit` is for record pipelines. Set `lag` to the real publication delay. A bar is not available the instant it closes if the feed publishes it minutes later.

## Uses and limits

The probe changes the future at four cut points. A function that only looks ahead under rare conditions can slip through, so add cuts at the boundaries that matter. The audit is only as honest as the `available_at` stamps, so pin what each time field means first (`time-semantics-contract`).
