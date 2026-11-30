---
name: moire
description: Find the slow hidden beat two near-periodic cycles produce when overlaid - the difference-frequency envelope, the long realignment (lcm) period, and the aliasing phantom a slightly-off sample rate creates. Use this whenever Max has two cycles/schedules/frequencies and wants to know how often they drift into or out of phase, when their peaks next coincide, whether a sampling rate will alias a signal, or asks "when do these two rhythms line up?". Pairs with resonance and phase-lock.
---

# moire

Overlay two slightly different gratings and a big slow pattern appears that is in neither - the moire beat. Any two cycles close in frequency do this: a slow envelope at the DIFFERENCE frequency, and a much longer period before their peaks exactly realign. It is why a wagon wheel looks to spin backwards on film, why a 59 Hz light flickers under a 60 Hz camera, and it answers the practical question "how often do these two cycles coincide / drift apart?".

## The tool (ships with this skill)

`moire.py` - pure stdlib, deterministic, selftest 6/6:

```
from moire import beat, beat_from_periods, alignment_period
beat(10, 11)                 # {beat_freq: 1.0, beat_period: 1.0}
beat_from_periods(100, 101)  # slow envelope period ~10100
alignment_period(7, 8)       # exact peak coincidence (lcm) = 56
python moire.py --selftest
```

- **beat** / **beat_from_periods**: the slow drift envelope (difference frequency / p1·p2 over |p1−p2|).
- **alignment_period**: for integer periods, the lcm - when the two cycles' peaks line up exactly again.

## Where it's useful

Two schedules (a daily job and a 25-hour one): when do they collide? A sensor sampled near a signal's own rate: will it alias into a slow phantom (use `beat` to find the phantom frequency)? Two periodic processes you suspect are interfering: `beat` gives the envelope you'd see. To find a single series' own period, use `resonance`; to test whether two oscillators are locked rather than drifting, use `phase-lock`.
