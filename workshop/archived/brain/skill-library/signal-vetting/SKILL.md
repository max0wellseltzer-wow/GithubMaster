---
name: signal-vetting
description: Vet one or many candidate signals against forward returns in one call - Spearman IC by horizon with peak and half-life, a Newey-West (HAC) t-stat on the overlapping forward return, and Benjamini-Hochberg false-discovery control across ALL signals tested, returning per-signal rows plus the survivors at q. Use this whenever Max has a batch of features/indicators/signals and asks "which of these actually predict anything?", "how long does this signal last?", or screens many ideas at once. Combines ic-decay, hac-regression and fdr-control.
---

# signal-vetting

Testing 40 signals at p < 0.05 hands you about two "discoveries" that are pure luck, and overlapping forward returns make every naive t-stat look stronger than it is. This skill runs the three honest checks together by importing the sibling tools, without copying their code. ic-decay shows how much a signal knows and how fast that fades. hac-regression gives a t-stat that survives the overlap. fdr-control decides which signals survive the whole batch.

## The tool (ships with this skill)

`vet.py` - stdlib + sibling tools, seeded, selftest 6/6, about 12 s:

```
from vet import vet
res = vet({"mom": mom, "rev": rev, ...}, returns, H=10, test_h=1, q=0.10)
res["survivors"]                      # names surviving BH at q
res["rows"]                           # per signal, sorted by p: ic_by_h, peak_h, peak_ic, half_life,
                                      #   slope, t_hac, p_hac, lags, survives
python vet.py --selftest
```

- **Alignment** follows the ic-decay contract: `signal[t]` is known at the end of bar t, and `returns[t]` is the return during bar t. Only bars strictly after t count as the forward return.
- **The IC curve** uses the marginal return at each horizon by default (`ic_kind="marginal"`), so the half-life reads as "when does the information arrive".
- **The significance test** regresses the *cumulative* forward return over `test_h` bars on the signal. It uses HAC lags = max(test_h - 1, the Newey-West plug-in).
- **Fix `test_h` before you look.** Choosing each signal's best horizon after seeing the results is a hidden extra search, and the FDR control doesn't account for it.
- Pass **every** signal you tried, because BH only controls the batch it is shown.

## Uses and limits

Paper-only research. A survivor is a candidate for `forward-score`, not a tradable edge. Next, run it through `backtest-verdict` for costs, deflation and PBO. Each signal is tested on a single time series. BH assumes independent or positively dependent tests. If your signals are heavily correlated in other ways, use `fdr.benjamini_yekutieli` (fdr-control) on the reported `p_hac` values.
