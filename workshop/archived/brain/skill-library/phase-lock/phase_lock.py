"""phase_lock - measure whether two oscillators are entrained to a fixed phase relationship (backs phase-lock).

Fascination: phase locking. Pendulum clocks on the same wall synchronize; the moon is tidally locked to Earth;
fireflies flash in unison. Coupled oscillators settle into a CONSTANT phase difference even if each wanders.
The phase-locking value (PLV) captures it: take the phase difference at each moment, average it as a unit
vector, and the length of that average is ~1 when the difference is constant (locked) and ~0 when it is random
(unlocked). A dependency-free coherence measure. Pure stdlib (math).

    from phase_lock import plv, is_locked
    python phase_lock.py --selftest   # 6/6; a constant offset locks (PLV~1); random phases don't (PLV~0)
"""
from __future__ import annotations

import math
import sys


def plv(phase_a, phase_b) -> float:
    """Phase-locking value in [0,1]: the length of the mean unit vector of the phase differences. 1 = perfectly
    locked (constant phase offset), 0 = no consistent relationship."""
    n = min(len(phase_a), len(phase_b))
    if n == 0:
        return 0.0
    c = sum(math.cos(phase_a[i] - phase_b[i]) for i in range(n)) / n
    s = sum(math.sin(phase_a[i] - phase_b[i]) for i in range(n)) / n
    return (c * c + s * s) ** 0.5


def is_locked(phase_a, phase_b, threshold: float = 0.9) -> dict:
    v = plv(phase_a, phase_b)
    return {"plv": round(v, 4), "locked": v >= threshold, "threshold": threshold}


def _lcg(seed):
    s = {"v": seed & 0x7FFFFFFF}

    def g():
        s["v"] = (1103515245 * s["v"] + 12345) & 0x7FFFFFFF
        return s["v"] / 0x7FFFFFFF
    return g


def _selftest() -> bool:
    ok = {}
    a = [0.1 * i for i in range(500)]
    # a constant phase offset -> perfectly locked
    b_locked = [0.1 * i + 0.7 for i in range(500)]
    ok["a constant phase offset is perfectly locked (PLV~1)"] = (plv(a, b_locked) > 0.999)
    ok["is_locked flags it locked"] = (is_locked(a, b_locked)["locked"] is True)
    # identical phases -> PLV 1
    ok["identical phases give PLV 1"] = (abs(plv(a, a) - 1.0) < 1e-9)
    # random independent phases -> PLV ~ 0 (not locked)
    g = _lcg(1)
    rnd = [2 * math.pi * g() for _ in range(2000)]
    rnd2 = [2 * math.pi * g() for _ in range(2000)]
    ok["random independent phases are not locked (PLV small)"] = (plv(rnd, rnd2) < 0.1)
    ok["is_locked flags random phases unlocked"] = (is_locked(rnd, rnd2)["locked"] is False)
    # a detuned oscillator (clearly faster) -> phase diff sweeps many full circles -> PLV ~ 0
    drift = [0.15 * i for i in range(500)]        # faster: phase diff wraps repeatedly -> unlocked
    ok["a detuned pair does not stay locked"] = (plv(a, drift) < 0.3)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  locked PLV={plv(a, b_locked):.3f}  random PLV={plv(rnd, rnd2):.3f}  drift PLV={plv(a, drift):.3f}")
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("phase_lock is a library: from phase_lock import plv, is_locked")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
