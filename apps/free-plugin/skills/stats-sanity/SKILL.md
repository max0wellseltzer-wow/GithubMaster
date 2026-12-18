---
name: stats-sanity
description: "Sanity checks for numbers: name the estimand and unit first, test on held-out data, count every variant tried, use controls and nulls, check magnitude, QC uploaded data. Use when asked to analyze data, is it significant, correlation, p-value, or does this make sense."
---

# Stats sanity

Run these before trusting or reporting any number. Quote the check you ran next to each claim.

## 1. Name it first (before looking at results)
Estimand, unit of analysis, primary outcome, missing-data plan. n counts independent units (sites, animals, donors), never wells or quadrats: report "n sites", not "n quadrats". Do not swap a proxy for the construct.

## 2. Held-out data
Tune on a dev half; report only on the half never used. Fix the metric and pass line first. If training improves but the holdout does not, flag overfit.

## 3. Best of k
Count every variant tried and report k beside the winner. Test the winner against a shuffled-label null. Call it JUDGED only if p <= 0.05/k, else NOT BEATEN; label the winner a HYPOTHESIS. By chance alone about 1 - 0.95^k of rows look significant (43% at k=11). `python3 -I scripts/bestofk.py` does the arithmetic.

## 4. Controls
Run a blank or shuffled control and one fresh replication. Partial out the confound (regress each variable on it, correlate the residuals) before reading a correlation. Compare to a simpler baseline or null model. Check lift against the base rate of the same population (8.7x, not 16x, once the base was matched).

## 5. Sample-size and leakage
Check a correlation at 3+ sample sizes; if it decays toward null at larger N, report null (one source case: 0.244 -> 0.049, measured in a repo's own research, not general). Count effective independent trials and match the null to the data's correlation. A null that passes far above chance is a leak. Would a random label shuffle destroy performance? If not, suspect leakage. Use 3-5 seeds; build the eval before the model.

## 6. Magnitude and sensitivity
Estimate the order of magnitude from first principles (units, frame, mass balance); investigate gaps over 3x. Sweep any hidden threshold or reference choice across its plausible range and report the spread. If a +-20% change flips the answer, test that input first. Run a bad-value run for missing items.

## 7. Effect size and base rate
Report effect size in real units beside significance (is it above the minimum meaningful change?). Give absolute risks or counts beside relative ones. Base rate decides what a positive means (prior -> likelihood -> posterior). Report median and IQR, or log ratios, not a mean ruled by outliers.

## 8. Data QC on uploaded numbers
`python3 -I scripts/qc.py data.csv [--key COL] [--qty COL --price COL --total COL]` prints rows, types, missing, ranges, duplicate keys, ID gaps, ragged rows, outliers, qty*price vs total, and Benford leading digits (chi-square only at n >= 30). Keep an exclusion log: rule, count, first row. A green pipeline does not prove correct data.

## Limits
These are checks, not proofs. Benford does not apply to bounded or assigned numbers. The sandbox has only what the user uploaded.
