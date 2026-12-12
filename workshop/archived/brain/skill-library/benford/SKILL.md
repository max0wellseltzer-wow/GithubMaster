---
name: benford
description: Test whether a dataset's leading digits follow Benford's law (a '1' leads ~30% of the time, a '9' under 5%) and flag a significant deviation - a classic first-pass anomaly/irregularity sniff test for naturally multi-scale numbers. Use this whenever Max wants to sanity-check a column of figures for fabrication or data-entry irregularity, screen accounting/transaction/metric data for anomalies, validate that real-world numbers look real, or asks "do these numbers look made up / off?". A sniff test, never proof. Pairs with data-hygiene and doubt-mind.
---

# benford

Many naturally multi-scale datasets - populations, prices, accounting figures, physical quantities - have a lopsided leading-digit distribution: about 30% start with 1, under 5% with 9, following log10(1 + 1/d). Numbers that are fabricated, clamped to a range, or capped often don't, which is why Benford's law is a classic first-pass screen for irregularity. This compares a dataset's leading digits to Benford's and flags a significant deviation.

## The tool (ships with this skill)

`benford.py` - pure stdlib (chi-square), deterministic, selftest 6/6:

```
from benford import benford_test, leading_digit
r = benford_test(numbers)
# r = {n, chi_square, conforms, observed, expected}
python benford.py --selftest   # a multi-scale series conforms (chi2 ~0.2); a clamped one deviates (chi2 huge)
```

- `conforms` is True when the chi-square statistic is below the p=0.05 critical value (8 dof) - i.e. no significant deviation from Benford.

## When it applies, and when it doesn't

Benford is expected only for data spanning several orders of magnitude from an unconstrained process - it does NOT apply to numbers confined to a narrow range (heights, dates, zip codes, anything with a built-in min/max or a fixed number of digits), and a non-conforming result there means nothing. Used on the right kind of data it is a cheap, powerful anomaly flag - but it is a SNIFF TEST: a deviation is a reason to look closer, never proof of fraud. Confirm anything it flags before drawing a conclusion (`doubt-mind`), and use it as one of the trust checks when onboarding a new data source (`data-hygiene`).
