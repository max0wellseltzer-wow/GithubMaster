---
name: survivorship-view
description: Estimates the unseen part of a sample that was cut off below a threshold by fitting a truncated normal, and reports the visible-to-total ratio and the survivor bias in the mean. Use this whenever Max looks at a list of winners, live funds or kept strategies and wonders what died. Pairs with dark-matter, winners-curse, negative-space and pov-core.
---

# survivorship-view

An AROUND lens of the point-of-view family (engine: pov-core). It looks at the graveyard behind a sample. If the items carry a status field (alive/dead, active/closed), the visible-to-total ratio and the survivor bias are counted directly. Otherwise the sample is treated as a normal population cut off below a threshold (default: the sample minimum). A truncated normal is fitted by the method of moments, giving the population mean, the visible fraction, the estimated number missing and the bias in the visible mean.

When that fit is implausible - (mean - cutoff)/sd at or below 1, which no truncated normal produces, or a fitted population more than 40x the sample - the lens reports `moment fit FAILED` with those numbers and falls back to a rank-based reflection estimate: the densest visible point (half-sample mode) stands for the centre of a symmetric population and the unseen mass below the cutoff mirrors the visible count above `2*centre - cutoff`. That is exact when the centre is in view and an over-estimate when it is hidden, so unless the density clearly rises from the cutoff to the densest point (`rise` z-score >= 2.5) the result is a bound: `visible at most X% of at least N`. The 2026-10-24 survey hit the failure on real fat-tailed returns: `visible 0% of an estimated 5177016789` where the truth was 1484 of 2713 = 55%; the fallback on that shape reads `visible at most 60% of at least 2477`.

## The tool (ships with this skill)

```
python survivorship_view.py --selftest
python survivorship_view.py <file|series|json> [--json] [--opt col=sharpe] [--opt cutoff=0.5]
```
```python
from survivorship_view import apply
apply(kept_sharpes, cutoff=0.5)["stats"]            # visible, missing, bias
```
Example: `visible fraction 31%: 1236 seen, about 2770 unseen below 0.5`
Fallback example: `moment fit FAILED: (mean - cutoff)/sd = 0.86 is below 1, which no truncated normal can produce ... Fallback: rank-based reflection`, then `visible at most 60% of at least 2477 (reflection bound; moment fit failed)`. `stats.fit` is `moments`, `reflection` (point) or `reflection-bound` (upper bound); `stats.rise` and `stats.moment_visible` carry the diagnostics.

## Uses and limits

- The truncated-normal fit assumes a normal population and a hard cutoff. Skewed populations or soft filters bias the estimate. With fewer than about 30 values the fit is rough.
- The reflection fallback assumes only symmetry and one mode; it is exact for any symmetric population whose centre is visible, and an upper bound when the centre may be hidden. Selftest: Student-t(3) cut at -0.3 recovers the visible fraction within 0.1; with the centre cut away it gives a bound, never 0%; a normal sample plus six outliers gets a point estimate within 0.05.
- Using the sample minimum as the cutoff understates the truncation a little. Pass the real cutoff when you know it.
- Paper-only for strategy lists: it estimates what is missing and does not recover it.
