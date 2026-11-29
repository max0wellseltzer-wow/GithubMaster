"""watershed - segment a series into basins separated by its valleys (backs the watershed skill).

Fascination: watershed segmentation. Rain falling on a landscape runs downhill and pools into basins separated
by ridge lines; flood the terrain and the basins are the natural regions. The 1-D version splits a series at its
VALLEYS (local minima) - each resulting segment is one basin containing a single peak. It's a shape-based
segmentation: where changepoint finds a shift in LEVEL, watershed finds the natural divisions between humps.
Pure stdlib.

    from watershed import segments
    python watershed.py --selftest   # 6/6; two humps split into two basins at the valley between them
"""
from __future__ import annotations

import sys


def segments(series) -> dict:
    """Split `series` at its local minima (valley floors). Returns the segments as (start, end) index pairs,
    the valley indices that divide them, and the basin count. A monotone series is one basin."""
    n = len(series)
    if n < 3:
        return {"segments": [(0, n - 1)] if n else [], "valleys": [], "n_basins": 1 if n else 0}
    valleys = [i for i in range(1, n - 1) if series[i] < series[i - 1] and series[i] <= series[i + 1]]
    bounds = [0] + valleys + [n - 1]
    segs = [(bounds[i], bounds[i + 1]) for i in range(len(bounds) - 1)]
    return {"segments": segs, "valleys": valleys, "n_basins": len(segs)}


def _selftest() -> bool:
    ok = {}
    # two humps separated by a valley at index 3
    two = [1, 5, 2, 0, 3, 7, 2]
    r = segments(two)
    ok["two humps become two basins"] = (r["n_basins"] == 2)
    ok["the split is at the valley floor (index 3)"] = (r["valleys"] == [3])
    ok["segments tile the series end to end"] = (r["segments"] == [(0, 3), (3, 6)])
    # a monotone rise is a single basin
    ok["a monotone series is one basin"] = (segments([1, 2, 3, 4, 5])["n_basins"] == 1)
    # three humps -> three basins (two valleys)
    three = [0, 4, 1, 5, 1, 6, 0]
    ok["three humps become three basins"] = (segments(three)["n_basins"] == 3)
    ok["a very short series is one basin"] = (segments([5, 7])["n_basins"] == 1)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("watershed is a library: from watershed import segments")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
