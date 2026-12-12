"""dendro - read a history of fat and lean periods from a sequence of 'ring widths' (backs the dendro skill).

Fascination: dendrochronology. A tree records its life in rings - wide rings for good years, narrow for lean,
and a run of narrow rings is a drought written in wood decades later. Any per-period magnitude series is a set
of rings: commits per week, revenue per month, active users per day. This reads that history - labeling each
period fat/normal/lean against the series' own baseline, finding the fattest and leanest, and detecting the
longest sustained drought (a run of lean periods). Pure stdlib.

    from dendro import read_rings
    python dendro.py --selftest   # 6/6; a drought run is found with its start and length
"""
from __future__ import annotations

import sys


def read_rings(widths, z_fat: float = 0.5, z_lean: float = -0.5) -> dict:
    """Label each period relative to the series mean/sd: fat (z > z_fat), lean (z < z_lean), else normal.
    Returns the labels, the fattest/leanest indices, and the longest drought (consecutive lean run)."""
    n = len(widths)
    if n == 0:
        return {"labels": [], "longest_drought": 0}
    mean = sum(widths) / n
    sd = (sum((w - mean) ** 2 for w in widths) / n) ** 0.5 or 1e-9
    labels = []
    for w in widths:
        z = (w - mean) / sd
        labels.append("fat" if z > z_fat else "lean" if z < z_lean else "normal")
    longest = cur = 0
    start = best_start = None
    for i, lab in enumerate(labels):
        if lab == "lean":
            if cur == 0:
                start = i
            cur += 1
            if cur > longest:
                longest, best_start = cur, start
        else:
            cur = 0
    return {"labels": labels, "mean": round(mean, 3),
            "fattest": max(range(n), key=lambda i: widths[i]),
            "leanest": min(range(n), key=lambda i: widths[i]),
            "longest_drought": longest, "drought_start": best_start,
            "good_years": [i for i, l in enumerate(labels) if l == "fat"]}


def _selftest() -> bool:
    ok = {}
    widths = [10, 11, 9, 10, 3, 2, 3, 2, 12, 11]   # a lean run at indices 4..7, a fat year at 8
    r = read_rings(widths)
    ok["detects the drought length (4)"] = (r["longest_drought"] == 4)
    ok["locates where the drought starts (index 4)"] = (r["drought_start"] == 4)
    ok["finds the fattest ring (index 8, width 12)"] = (r["fattest"] == 8)
    ok["finds the leanest ring (index 5, width 2)"] = (r["leanest"] == 5)
    ok["the lean years are labeled lean"] = all(r["labels"][i] == "lean" for i in (4, 5, 6, 7))
    # a steady series has no drought
    ok["a steady series shows no drought"] = (read_rings([10, 10, 10, 10, 10])["longest_drought"] == 0)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("dendro is a library: from dendro import read_rings")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
