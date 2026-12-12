"""tessellation - verify a set of intervals tiles a range with no gaps and no overlaps (part of the interval-merge skill).

Fascination: tessellation. A good tiling covers the plane with no gaps and no overlaps - every point belongs to
exactly one tile. The 1-D version is a surprisingly common correctness check: bin edges that must cover a range,
time windows that must have no holes and no double-coverage, key-ranges sharded across nodes, schedule blocks.
A gap means something is uncovered; an overlap means something is double-counted - both are bugs. This checks a
set of intervals against a target range and names the gaps and overlaps. Pure stdlib.

    from tessellation import check_cover
    python tessellation.py --selftest   # 6/6; a perfect tiling passes; gaps and overlaps are each caught & named
"""
from __future__ import annotations

import sys


def check_cover(intervals, lo, hi) -> dict:
    """Do `intervals` ([a, b] pairs) tile [lo, hi] with no gaps or overlaps? Returns covers (bool) plus the
    list of gap and overlap sub-intervals found."""
    iv = sorted([list(x) for x in intervals])
    gaps, overlaps = [], []
    cov_end = lo
    for a, b in iv:
        if a > cov_end:
            gaps.append([cov_end, a])
        elif a < cov_end:
            overlaps.append([a, min(cov_end, b)])
        cov_end = max(cov_end, b)
    if cov_end < hi:
        gaps.append([cov_end, hi])
    first_ok = bool(iv) and iv[0][0] <= lo
    covers = (not gaps) and (not overlaps) and cov_end >= hi and first_ok
    return {"covers": covers, "gaps": gaps, "overlaps": overlaps}


def _selftest() -> bool:
    ok = {}
    ok["a perfect tiling of [0,10] passes"] = (check_cover([[0, 3], [3, 7], [7, 10]], 0, 10)["covers"] is True)
    g = check_cover([[0, 3], [4, 10]], 0, 10)
    ok["a gap is caught"] = (g["covers"] is False and g["gaps"] == [[3, 4]])
    o = check_cover([[0, 5], [3, 10]], 0, 10)
    ok["an overlap is caught and named"] = (o["covers"] is False and o["overlaps"] == [[3, 5]])
    t = check_cover([[0, 5]], 0, 10)
    ok["incomplete coverage leaves a trailing gap"] = (t["covers"] is False and t["gaps"] == [[5, 10]])
    lead = check_cover([[2, 10]], 0, 10)
    ok["a leading gap is caught"] = (lead["gaps"] == [[0, 2]])
    ok["order of the intervals does not matter"] = (check_cover([[7, 10], [0, 3], [3, 7]], 0, 10)["covers"] is True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("tessellation is a library: from tessellation import check_cover")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
