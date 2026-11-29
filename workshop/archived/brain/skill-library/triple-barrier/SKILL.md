---
name: triple-barrier
description: Label trades the way they'd actually play out - Lopez de Prado's triple-barrier method (profit-take and stop-loss scaled by causal EWMA volatility, plus a time limit; label = whichever is hit first) and meta-labeling (did the primary model's bet win?) - with each label's end bar t1 for leak-free splitting. Use this whenever Max builds a target/label for a trading model, asks "what should the model predict?", tests a signal with stops and take-profits, wants a "take this trade or not?" filter on top of an existing signal, or uses fixed-horizon returns as labels (paper-only research). Pairs with walk-forward-split, market-impact, hac-regression, isotonic-calibration and signal-nulls.
---

# triple-barrier

"Next 10-day return" is a poor label. It ignores the path, so a trade that was stopped out at -8% on day 2 gets labelled a winner because it recovered by day 10. Triple-barrier labels each event by what a real position with a stop, a target and a time limit would have done. The barriers scale with recent volatility, so a 2% move counts for more in a calm market than in a wild one.

## The tool (ships with this skill)

`triple_barrier.py` - pure stdlib, selftest 9/9:

```
from triple_barrier import ewma_vol, triple_barrier, meta_label
labels = triple_barrier(prices, events=range(20, len(prices)), up=2, down=2, horizon=10)
# -> [{t, t1, label (+1/-1/0), ret, barrier ('up'|'down'|'time'), truncated}, ...]
meta = meta_label(prices, events, side=primary_sides, up=2, down=2, horizon=10)   # 1 = the bet won
python triple_barrier.py --selftest
```

- `up` and `down` are multiples of `vol_t`, a causal EWMA of returns up to bar t (the selftest proves that rewriting the future leaves vol_t unchanged). `horizon` is the vertical barrier, in bars. `sign_at_vertical=True` labels timeouts by the sign of their return instead of 0.
- Each label spans `t` to `t1`. Give that horizon to `walk-forward-split` (purge and embargo), or overlapping labels leak across folds.

## Uses and limits

Use it to build targets for any trading classifier, and use meta-labels to learn when to trust an existing signal. Barrier placement alone shapes the label balance: on 3,000 driftless paths, a 1.5-vol take-profit against a 1.0-vol stop gave 1260 wins and 1696 losses with zero skill. Compare every result against that null (`signal-nulls`). Bars are checked at closes, so intrabar touches and gaps through a stop are missed. Barriers ignore costs (`market-impact`). Paper-only.
