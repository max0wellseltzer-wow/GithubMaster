---
name: time-lapse
description: Compresses a long series into N frames of bucket means and reports the trend visible only when compressed - frame slope, monotone runs and sign agreement versus the noisy step-level view. Use this whenever Max is staring at noisy daily data and asks where it is actually going. Pairs with pov-core, slow-motion, hurst and regime-split.
---

# time-lapse

A **time / scale** lens that speeds the clock up. The series is cut into N equal frames, each shown as its mean (a long exposure). Two viewers are then compared: one watching step by step (share of up steps) and one watching the time-lapse (share of up frame moves, the longest monotone run, the slope per bar). When the frames agree (80 percent or more one way) and the steps look like a coin flip (under 65 percent), the trend is VISIBLE ONLY WHEN COMPRESSED.

## The tool (ships with this skill)

`time_lapse.py` - pure stdlib on pov-core, selftest 7/7. Reads `series`.

```
python time_lapse.py prices.csv --opt frames=10
python time_lapse.py --selftest
```
```
from time_lapse import apply, frames_of     # stats: frame_agree, step_agree, slope_per_bar, hidden_trend, monotone_run
```
Example: `[time-lapse] (series) 8 frames of ~3.0 bars: net up +9.133; frames agree 71%, steps agree 65%`

## Uses and limits

- Use it on a noisy metric (daily PnL, nightly runtime, a price) to see whether there is a direction at all.
- Bucket means hide anything shorter than a frame and smooth turning points. Try two frame counts.
- With few frames, agreement is coarse: 8 frames give only 7 moves.
- Paper-only: a compressed trend in history is a description, not an edge.
