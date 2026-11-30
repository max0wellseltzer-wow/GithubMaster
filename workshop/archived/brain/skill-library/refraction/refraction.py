"""refraction - how a ray bends crossing a boundary, and when it cannot cross at all (backs the refraction skill).

Fascination: refraction. Light changes speed crossing between media and so bends (Snell's law); going from a
slow medium to a fast one past a critical angle it cannot escape at all - total internal reflection, the effect
that traps light in a fiber-optic cable. This computes the refracted angle, detects total internal reflection,
and gives the critical angle. Exact optics, pure stdlib - a precise boundary-crossing primitive and a clean
model of 'a signal that can't escape past a critical threshold'.

    from refraction import snell, critical_angle
    python refraction.py --selftest   # 6/6; a ray bends toward normal into denser glass; TIR past critical
"""
from __future__ import annotations

import math
import sys


def snell(theta_in_deg: float, n1: float, n2: float) -> dict:
    """Refract a ray at angle theta_in (degrees from the normal) crossing from index n1 into n2. Returns the
    refracted angle, or flags total internal reflection when no real refraction exists (n1 > n2 past critical)."""
    s = n1 * math.sin(math.radians(theta_in_deg)) / n2
    if abs(s) > 1:
        return {"refracted": False, "total_internal_reflection": True, "angle": None}
    return {"refracted": True, "total_internal_reflection": False,
            "angle": round(math.degrees(math.asin(s)), 4)}


def critical_angle(n1: float, n2: float):
    """The incidence angle (degrees) beyond which total internal reflection occurs. Only exists going into a
    LESS dense medium (n1 > n2); None otherwise."""
    if n1 <= n2:
        return None
    return round(math.degrees(math.asin(n2 / n1)), 4)


def _selftest() -> bool:
    ok = {}
    # air (1.0) -> glass (1.5): the ray bends TOWARD the normal (refracted angle < incidence)
    r = snell(30, 1.0, 1.5)
    ok["entering a denser medium bends toward the normal"] = (r["refracted"] and r["angle"] < 30)
    ok["the refracted angle matches Snell (~19.47 deg)"] = (abs(r["angle"] - 19.4712) < 1e-2)
    # glass (1.5) -> air (1.0): critical angle ~41.8 deg
    ca = critical_angle(1.5, 1.0)
    ok["critical angle glass->air is ~41.8 deg"] = (abs(ca - 41.8103) < 1e-2)
    # past the critical angle -> total internal reflection (the ray is trapped)
    tir = snell(50, 1.5, 1.0)
    ok["past critical angle -> total internal reflection"] = (tir["total_internal_reflection"] is True and tir["angle"] is None)
    # below the critical angle it still escapes
    ok["below critical angle the ray still refracts out"] = (snell(30, 1.5, 1.0)["refracted"] is True)
    # going into a denser medium there is no critical angle (never TIR)
    ok["no critical angle going into a denser medium"] = (critical_angle(1.0, 1.5) is None)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("refraction is a library: from refraction import snell, critical_angle")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
