---
name: phase-lock
description: Measure whether two oscillating series are entrained to a constant phase relationship (synchronized) via the phase-locking value - ~1 when locked, ~0 when drifting or independent. Use this whenever Max wants to know if two cyclic/periodic signals are synchronized, in sync vs drifting apart, coupled or independent, or asks "are these two rhythms locked together?" (clocks, heartbeats, markets, schedules, coupled processes). Pairs with moire and resonance.
---

# phase-lock

Pendulum clocks on one wall drift into step; the moon keeps one face to Earth; fireflies flash together. Coupled oscillators settle into a CONSTANT phase difference even while each one wanders - and the phase-locking value (PLV) measures exactly that. Take the phase difference at each instant, average it as a unit vector, and the length of that average is ~1 when the difference holds steady (locked) and ~0 when it sweeps the circle (unlocked/independent).

## The tool (ships with this skill)

`phase_lock.py` - pure stdlib (math only), deterministic, selftest 6/6:

```
from phase_lock import plv, is_locked
plv(phase_a, phase_b)            # 0..1 coherence
is_locked(phase_a, phase_b, threshold=0.9)   # {plv, locked, threshold}
python phase_lock.py --selftest  # constant offset PLV~1; random phases ~0; a detuned pair ~0
```

- Inputs are PHASE sequences (radians). A constant offset locks (PLV 1); a detuned pair whose phase difference wraps the circle unlocks (PLV ~0).

## Reading it, and a caveat

A high PLV means two rhythms are moving in lockstep (one can be used to anticipate the other); a low PLV means they are independent or drifting. The measure needs genuine phases - if you have raw signals, extract phase first (e.g. by the angle of the analytic signal, or relative to a detected period from `resonance`). PLV is symmetric and says nothing about WHICH drives which, and like any correlation it is not causation - two things can lock because a third drives both. To instead quantify how two cycles of DIFFERENT period drift past each other, use `moire`.
