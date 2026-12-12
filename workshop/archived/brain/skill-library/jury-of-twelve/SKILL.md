---
name: jury-of-twelve
description: Has twelve template jurors with fixed feature weights vote on each claim sentence from its evidence features (number, source, hedge, absolute, cause), with a reason per vote and a 10-of-12 rule that flags hung juries. Use this whenever Max wants a quick verdict on which claims in a note would survive a mixed panel. Pairs with skeptic-eye, opponent-lawyer, council-of-views and pov-core.
---

# jury-of-twelve

A PERSONA and PLURAL lens of the point-of-view family (engine: pov-core). Twelve fixed jurors hear every claim. They are an empiricist, a skeptic, a statistician, a lawyer, an engineer, a historian, a risk officer, a trader, an optimist, a pessimist, a plain reader and a pragmatist. Each juror is a weight vector over seven evidence features plus a temperament bias, and votes accept or reject with the feature that pushed it. Ten votes either way give a verdict. Anything else is a HUNG jury, and the split shows how contested the claim is.

## The tool (ships with this skill)

```
python jury_of_twelve.py --selftest
python jury_of_twelve.py <file|text> [--json]
```
```python
from jury_of_twelve import apply, deliberate
v = apply(note); v["stats"]            # {'accepted': n, 'rejected': n, 'hung': n}
deliberate("Sharpe was 1.2 on 400 trades from the log.")["votes"]   # (juror, accept?, reason) x 12
```

Example: `HUNG 7-5: The trend filter probably helps because volatility clusters ... | dissent: empiricist (has specific); skeptic (cause)`

## Uses and limits

- The jurors read cue words, not meaning. A claim with a number and a source word passes even if the number is wrong.
- The weights are fixed by hand, so the jury is a consistent panel, not a calibrated one.
- Reads text and plans. Claims need 3 or more words.
