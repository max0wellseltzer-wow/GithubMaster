---
name: slow-motion
description: Upsamples a series around its largest event by linear interpolation and splits the event into onset, peak and decay phases with their timings, rise and decay rates and the half-recovery time. Use this whenever Max wants to see a crash, spike or outage step by step instead of as one jump. Pairs with pov-core, changepoint, half-life and time-lapse.
---

# slow-motion

A **time / scale** lens that slows the clock down around one moment. It finds the largest single step (the event) and splits it into three phases. ONSET is the run of same-direction steps leading into the event. PEAK is where the move stopped. DECAY is the way back, measured in bars to half and to full recovery. The clip is replayed at `factor` frames per bar, and the frame carrying the most motion is named. The in-rate to out-rate ratio shows whether the event came fast and left slow.

## The tool (ships with this skill)

`slow_motion.py` - pure stdlib on pov-core, selftest 7/7. Reads `series`.

```
python slow_motion.py prices.csv --opt factor=4
python slow_motion.py --selftest
```
```
from slow_motion import apply, upsample    # stats: event_bar, onset, peak, half_recovery, full_recovery, asymmetry
```
Example: `[slow-motion] (series) drop of -7.5 at bar 7: onset 0 bar(s), peak at bar 9, half-recovery 3 bar(s); in 3.75/bar, out 1.25/bar`

## Uses and limits

- Use it on a crash bar, a latency spike or a nightly-runtime jump to see how it built up and how it unwound.
- It looks at one event, the largest step. For several events, cut the series around each one first.
- Interpolated frames invent no information. They only spread the bars out.
- Paper-only: recovery times in history are not a forecast.
