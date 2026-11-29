---
name: double-exposure
description: Overlay two periods of one series or two halves of one text and highlight what differs, with a KS gap, the biggest aligned differences and the words found in only one. Use this whenever Max asks what changed between the first and second half or between before and after. Pairs with regime-split, changepoint and time-lapse.
---

# double-exposure

A TIME lens of the point-of-view family (engine: pov-core). Two frames are exposed on one piece of film, so whatever stayed the same overlaps and whatever changed shows as a ghost. For a series, the lens cuts at `split` (default the middle) and rebases each period to 100 at its own start. It then reports the bar offsets where the two periods part most, each period's step mean and volatility, and the two-sample KS distance between their step distributions. For a text, it cuts at a `---` line (or the middle sentence) and lists the content words only one half uses and the biggest frequency shifts in the shared ones.

## The tool (ships with this skill)

```
python double_exposure.py --selftest
python double_exposure.py <series.csv|note.md> [--opt split=12] [--json]
```
```python
from double_exposure import apply, ks
v = apply(closes, split=250); v["stats"]["ks"], v["stats"]["widest_gap_at"]
v = apply("old note\n---\nnew note"); v["stats"]["only_first"], v["stats"]["only_second"]
```
Example: `[double-exposure] (series) two exposures of 12 and 12 bars: KS step distance 0.18, widest gap +9.9 (rebased) at bar 9`

## Uses and limits

- The overlay aligns by bar offset, not by calendar, so periods of different lengths are compared only over the shorter one.
- The KS distance has no p-value here, and autocorrelated steps make any naive p-value too optimistic anyway.
- Text mode works on word sets. A reworded sentence with the same meaning still shows up as a change.
- Market periods: paper-only.
