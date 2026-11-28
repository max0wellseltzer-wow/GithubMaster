---
name: negative-capability
description: Holds two contradictory hypotheses side by side (drift versus random walk, related versus unrelated) and lists the statistics that would separate them with the extra sample needed to decide. Use this whenever Max is tempted to settle a question that the data cannot yet settle. Pairs with sprt-sequential, falsifier-view, steelman and pov-core.
---

# negative-capability

An EPISTEMIC lens of the point-of-view family (engine: pov-core). Keats called it the capacity to stay in uncertainty without reaching for a conclusion. This lens keeps both hypotheses open and shows what would separate them. For a series it pits H-drift against H-walk using drift t, the lag-1 autocorrelation of steps and the variance ratio VR(q). For items it pits H-related against H-unrelated using Pearson r and Spearman rho (Fisher z). Each statistic gets its value, what each hypothesis predicts, its z, whether it decides at |z| >= 2, and the total sample that would decide it if the observed effect is real.

## The tool (ships with this skill)

```
python negative_capability.py --selftest
python negative_capability.py <series|items.json> [--opt x=COL --opt y=COL --opt z=2] [--json]
```
```python
from negative_capability import apply
apply(closes)["stats"]   # open, decided_by, cheapest_n
```
Example: `[negative-capability] (series) H-drift and H-walk both stay open: none of 3 separating statistics decides; the cheapest would need ~77 obs`

## Uses and limits

- The sample needed is n * (z_crit / |z|)^2. It assumes the observed effect size is the true one, which is optimistic, and the Fisher-z version ignores the -3 correction.
- The z thresholds are uncorrected for testing three statistics. Use significance-budget or sprt-sequential for a real decision.
- This is paper-only research. Deciding H-drift is not a trading edge.
