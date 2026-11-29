"""parallax - triangulate a hidden position from two offset observations (backs the parallax skill).

Fascination: parallax. Hold a finger up and blink each eye - it jumps against the background, and the size of
that jump tells you how far away it is. Two viewpoints a known distance apart, each with a bearing to the same
target, pin down where the target is - and the nearer it is, the bigger the angular difference (more parallax).
It's how astronomers measure star distances and how stereo vision gauges depth. This triangulates the target's
position and distance from a baseline and two angles. Pure stdlib (exact trig).

    from parallax import triangulate
    python parallax.py --selftest   # 6/6; recovers a known target; a nearer target shows more parallax
"""
from __future__ import annotations

import math
import sys


def triangulate(baseline: float, angle_left_deg: float, angle_right_deg: float) -> dict:
    """Two observers on the x-axis at (0,0) and (baseline,0), each measuring the bearing (degrees from +x) to a
    common target with y>0. Returns the target position, its distance from the left observer, and the parallax
    angle (how much the bearings differ). Parallel rays (equal bearings) can't be resolved."""
    tL = math.tan(math.radians(angle_left_deg))
    tR = math.tan(math.radians(angle_right_deg))
    if abs(tL - tR) < 1e-12:
        return {"resolved": False, "reason": "parallel rays (no parallax)"}
    tx = -baseline * tR / (tL - tR)
    ty = tx * tL
    return {"resolved": True, "target": (round(tx, 4), round(ty, 4)),
            "distance": round((tx * tx + ty * ty) ** 0.5, 4),
            "parallax_angle": round(abs(angle_left_deg - angle_right_deg), 4)}


def _selftest() -> bool:
    ok = {}
    # target (3,4): left bearing atan2(4,3)=53.13, right from (2,0) atan2(4,1)=75.96
    r = triangulate(2, 53.1301, 75.9638)
    ok["recovers the target position (3,4)"] = (abs(r["target"][0] - 3) < 1e-2 and abs(r["target"][1] - 4) < 1e-2)
    ok["recovers the distance (5)"] = (abs(r["distance"] - 5) < 1e-2)
    # a near vs far target: compute bearings for each and compare parallax
    def bearings(tx, ty, b):
        return (math.degrees(math.atan2(ty, tx)), math.degrees(math.atan2(ty, tx - b)))
    nearL, nearR = bearings(3, 4, 2)
    farL, farR = bearings(30, 40, 2)
    near = triangulate(2, nearL, nearR)
    far = triangulate(2, farL, farR)
    ok["a near target shows more parallax than a far one"] = (near["parallax_angle"] > far["parallax_angle"])
    ok["the far target is recovered at its greater distance"] = (far["distance"] > near["distance"])
    # parallel rays (same bearing from both) cannot be resolved
    ok["parallel rays are unresolved"] = (triangulate(2, 60, 60)["resolved"] is False)
    # a wider baseline still recovers the same target
    wideL, wideR = bearings(3, 4, 1)
    ok["a different baseline recovers the same target"] = (
        abs(triangulate(1, wideL, wideR)["target"][0] - 3) < 1e-2)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  near parallax={near['parallax_angle']} deg vs far {far['parallax_angle']} deg")
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("parallax is a library: from parallax import triangulate")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
