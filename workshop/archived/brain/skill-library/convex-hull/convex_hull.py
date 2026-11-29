"""convex_hull - the minimal boundary that wraps a set of 2-D points (backs the convex-hull skill).

Fascination: surface tension. A soap film pulls itself to the tightest boundary that encloses what it must; a
rubber band snapped around a handful of pins settles on the outermost ones. The convex hull is that boundary -
the smallest convex shape containing every point, defined by the EXTREME points (the rest are interior and
irrelevant to the outline). It answers "what's the outer envelope of this set, and which points define it?".
Andrew's monotone-chain algorithm, pure stdlib.

    from convex_hull import hull, point_in_hull
    python convex_hull.py --selftest   # 6/6; a square + interior points hulls to the 4 corners; inside/outside correct
"""
from __future__ import annotations

import sys


def _cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def hull(points):
    """The convex hull vertices in counter-clockwise order (Andrew's monotone chain). Interior and collinear
    points are dropped; the result is the minimal set of extreme points that enclose everything."""
    pts = sorted(set(map(tuple, points)))
    if len(pts) <= 2:
        return pts
    lower = []
    for p in pts:
        while len(lower) >= 2 and _cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(pts):
        while len(upper) >= 2 and _cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def point_in_hull(pt, hull_pts) -> bool:
    """True if pt is inside (or on) the convex hull given by its CCW vertices."""
    n = len(hull_pts)
    if n < 3:
        return False
    for i in range(n):
        a, b = hull_pts[i], hull_pts[(i + 1) % n]
        if _cross(a, b, pt) < -1e-12:      # strictly outside one edge (CCW) -> outside
            return False
    return True


def _selftest() -> bool:
    ok = {}
    square = [(0, 0), (4, 0), (4, 4), (0, 4), (2, 2), (1, 1), (3, 2)]   # 4 corners + interior points
    h = hull(square)
    ok["the hull is the four corners"] = (set(h) == {(0, 0), (4, 0), (4, 4), (0, 4)})
    ok["interior points are dropped"] = ((2, 2) not in h and (1, 1) not in h)
    # collinear points on an edge are not hull vertices
    hc = hull([(0, 0), (1, 0), (2, 0), (2, 2), (0, 2)])
    ok["collinear edge points are dropped"] = ((1, 0) not in hc and len(hc) == 4)
    ok["an interior point tests inside"] = (point_in_hull((2, 2), h) is True)
    ok["an exterior point tests outside"] = (point_in_hull((5, 5), h) is False)
    ok["a corner tests inside (on the boundary)"] = (point_in_hull((0, 0), h) is True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("convex_hull is a library: from convex_hull import hull, point_in_hull")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
