"""tropism - combine competing directional stimuli into one net growth direction (backs the tropism skill).

Fascination: tropisms. A plant shoot feels light pulling one way (phototropism) and gravity another
(gravitropism) and grows in the direction that INTEGRATES them, weighted by each stimulus's strength. That is a
clean multi-objective steering primitive: given several drives, each a direction and a strength, compute the
single resultant direction - a dominant drive wins, balanced opposing drives cancel. Pure stdlib (2-D vectors;
generalizes to n-D).

    from tropism import net_direction
    python tropism.py --selftest   # 6/6; a dominant stimulus wins; equal opposing stimuli cancel (undecided)
"""
from __future__ import annotations

import sys


def net_direction(stimuli) -> dict:
    """stimuli: list of {"dir": (dx, dy), "strength": w}. Returns the normalized resultant direction (the way
    to grow), the resultant magnitude (how decisive the pull is), and `undecided` when the drives cancel."""
    sx = sum(s["strength"] * s["dir"][0] for s in stimuli)
    sy = sum(s["strength"] * s["dir"][1] for s in stimuli)
    mag = (sx * sx + sy * sy) ** 0.5
    if mag < 1e-12:
        return {"direction": (0.0, 0.0), "magnitude": 0.0, "undecided": True}
    return {"direction": (round(sx / mag, 6), round(sy / mag, 6)), "magnitude": round(mag, 6), "undecided": False}


def _selftest() -> bool:
    ok = {}
    light = {"dir": (1, 0), "strength": 1.0}     # pull +x
    gravity = {"dir": (0, -1), "strength": 1.0}  # pull -y
    r = net_direction([light, gravity])
    ok["two equal perpendicular drives give the diagonal"] = (abs(r["direction"][0] - 0.7071) < 1e-3
                                                              and abs(r["direction"][1] + 0.7071) < 1e-3)
    # a dominant stimulus wins
    dom = net_direction([{"dir": (1, 0), "strength": 10.0}, {"dir": (0, -1), "strength": 1.0}])
    ok["a dominant stimulus points mostly its way"] = (dom["direction"][0] > 0.95)
    # equal opposing stimuli cancel
    opp = net_direction([{"dir": (1, 0), "strength": 1.0}, {"dir": (-1, 0), "strength": 1.0}])
    ok["equal opposing drives cancel (undecided)"] = (opp["undecided"] is True and opp["magnitude"] == 0.0)
    # the result is a unit vector when decisive
    mag = (r["direction"][0] ** 2 + r["direction"][1] ** 2) ** 0.5
    ok["the net direction is a unit vector"] = (abs(mag - 1.0) < 1e-3)
    # stronger pull => larger resultant magnitude (more decisive)
    weak = net_direction([{"dir": (1, 0), "strength": 0.5}])
    strong = net_direction([{"dir": (1, 0), "strength": 5.0}])
    ok["magnitude reflects decisiveness"] = (strong["magnitude"] > weak["magnitude"])
    # a single stimulus just points its way
    ok["a single stimulus points straight at it"] = (net_direction([light])["direction"] == (1.0, 0.0))
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("tropism is a library: from tropism import net_direction")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
