"""supersaturation - detect a system held past its stable point, primed for a sudden release (backs supersaturation).

Fascination: supersaturation. A solution cooled carefully can hold far more dissolved than equilibrium allows -
it sits in a metastable state, looking calm, until a single seed crystal triggers sudden, total crystallization.
Backlogs, pressures, and risks do this: they accumulate quietly past a safe threshold and then discharge all at
once when something nucleates. This measures how far past the threshold a level sits (the supersaturation
ratio), flags the metastable 'primed' zone BEFORE the release, and tells you a release is imminent once a
trigger appears. Pure stdlib - a forward-looking precursor, not an after-the-fact detector.

    from supersaturation import state, will_release
    python supersaturation.py --selftest   # 6/6; above-threshold is primed; release needs both excess AND a trigger
"""
from __future__ import annotations

import math
import sys


def state(level: float, threshold: float) -> dict:
    """Where is the system relative to its stable capacity? ratio = level/threshold; zone = undersaturated
    (<1) / saturated (==1) / supersaturated (>1, metastable and primed to release); excess = level - threshold."""
    ratio = level / threshold if threshold else math.inf
    if ratio < 1 - 1e-12:
        zone = "undersaturated"
    elif abs(ratio - 1) <= 1e-12:
        zone = "saturated"
    else:
        zone = "supersaturated"
    return {"ratio": round(ratio, 4), "zone": zone, "primed": ratio > 1 + 1e-12,
            "excess": round(level - threshold, 4)}


def will_release(level: float, threshold: float, nucleation: bool) -> bool:
    """A sudden release happens only when the system is supersaturated AND a nucleation trigger is present -
    either alone is quiet (excess with no trigger just keeps building; a trigger below threshold does nothing)."""
    return bool(nucleation and level > threshold)


def _selftest() -> bool:
    ok = {}
    ok["below threshold is undersaturated, not primed"] = (state(8, 10)["zone"] == "undersaturated"
                                                           and state(8, 10)["primed"] is False)
    ok["at threshold is saturated"] = (state(10, 10)["zone"] == "saturated")
    s = state(12, 10)
    ok["above threshold is supersaturated and primed"] = (s["zone"] == "supersaturated" and s["primed"] is True)
    ok["reports the supersaturation ratio and excess"] = (s["ratio"] == 1.2 and s["excess"] == 2.0)
    ok["release needs BOTH excess and a trigger"] = (will_release(12, 10, True) is True
                                                     and will_release(12, 10, False) is False)
    ok["a trigger below threshold does nothing"] = (will_release(8, 10, True) is False)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("supersaturation is a library: from supersaturation import state, will_release")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
