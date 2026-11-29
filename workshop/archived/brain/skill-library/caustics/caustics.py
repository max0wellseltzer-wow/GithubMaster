"""caustics - find the concentration points where many paths converge (backs the caustics skill).

Fascination: caustics - the bright, shimmering curves at the bottom of a swimming pool, where sunlight refracted
by the wavy surface FOCUSES. Countless rays pile up along those lines; that is where the energy concentrates.
Many systems have caustics: where do requests, trajectories, errors, or arrivals pile up? This bins endpoints
and finds the focus - the location where an outsized fraction concentrates - versus a diffuse spread with no
hotspot. Pure stdlib (1-D; the same idea extends to a grid).

    from caustics import focal_points
    python caustics.py --selftest   # 6/6; a focused set has a clear hotspot; a uniform spread has none
"""
from __future__ import annotations

import sys


def focal_points(points, bins: int = 10, lo=None, hi=None, min_fraction: float = 0.3) -> dict:
    """Bin `points` and find where they concentrate. Returns the per-bin counts, the peak bin and its range,
    the concentration (peak count / total), and the `foci` (bins holding at least `min_fraction` of all points)."""
    pts = list(points)
    if not pts:
        return {"foci": [], "peak_bin": None, "concentration": 0.0}
    lo = min(pts) if lo is None else lo
    hi = max(pts) if hi is None else hi
    if hi == lo:
        return {"counts": [len(pts)], "peak_bin": 0, "peak_range": (lo, hi),
                "foci": [0], "concentration": 1.0}
    width = (hi - lo) / bins
    counts = [0] * bins
    for p in pts:
        idx = min(bins - 1, int((p - lo) / width))
        counts[idx] += 1
    total = len(pts)
    peak = max(range(bins), key=lambda i: counts[i])
    foci = [i for i in range(bins) if counts[i] >= min_fraction * total]
    return {"counts": counts, "peak_bin": peak,
            "peak_range": (round(lo + peak * width, 4), round(lo + (peak + 1) * width, 4)),
            "foci": foci, "concentration": round(counts[peak] / total, 4)}


def _lcg(seed):
    s = {"v": seed & 0x7FFFFFFF}

    def g():
        s["v"] = (1103515245 * s["v"] + 12345) & 0x7FFFFFFF
        return s["v"] / 0x7FFFFFFF
    return g


def _selftest() -> bool:
    ok = {}
    g = _lcg(1)
    # a focused set: most points cluster tightly inside one bin (near 5.5), a few scattered across 0..10
    focused = [5.5 + 0.2 * (g() - 0.5) for _ in range(90)] + [10 * g() for _ in range(10)]
    r = focal_points(focused, bins=10, lo=0, hi=10)
    ok["a focused set has a clear hotspot"] = (r["concentration"] > 0.8)
    ok["the hotspot is located near 5.5"] = (r["peak_range"] == (5.0, 6.0))
    ok["it reports at least one focus"] = (len(r["foci"]) >= 1)
    # a uniform spread: no strong focus
    uniform = [10 * g() for _ in range(1000)]
    ru = focal_points(uniform, bins=10, lo=0, hi=10)
    ok["a uniform spread has low concentration"] = (ru["concentration"] < 0.2)
    ok["a uniform spread has no focus at min_fraction 0.3"] = (ru["foci"] == [])
    # all points identical -> a single total focus
    ok["identical points focus completely"] = (focal_points([3, 3, 3])["concentration"] == 1.0)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  focused concentration={r['concentration']} at {r['peak_range']}; uniform concentration={ru['concentration']}")
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("caustics is a library: from caustics import focal_points")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
