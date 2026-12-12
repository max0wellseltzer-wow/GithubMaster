"""local_contrast - flag a point that stands out from its LOCAL neighborhood, not the global mean (backs local-contrast).

Fascination: camouflage and how eyes defeat it. An animal hidden against the whole scene is still given away by
a local edge - a patch that doesn't match what's right around it. Global statistics miss that: a value can sit
comfortably in the overall range yet be glaringly wrong next to its neighbors (a spike on a ramp, an outlier
within a trend). This scores each point against a sliding LOCAL window, so it catches the locally-anomalous
that a global z-score would hide. Pure stdlib.

    from local_contrast import anomalies
    python local_contrast.py --selftest   # 6/6; a spike (even riding a trend) is caught; a smooth ramp is not
"""
from __future__ import annotations

import sys


def anomalies(series, window: int = 5, z: float = 3.0) -> list:
    """Return (index, local_zscore) for points that deviate more than `z` standard deviations from their local
    neighborhood (the `window` points on each side, excluding the point itself)."""
    n = len(series)
    out = []
    for i in range(n):
        lo, hi = max(0, i - window), min(n, i + window + 1)
        nb = [series[j] for j in range(lo, hi) if j != i]
        if len(nb) < 2:
            continue
        m = sum(nb) / len(nb)
        sd = (sum((v - m) ** 2 for v in nb) / len(nb)) ** 0.5
        if sd == 0:
            if series[i] != m:
                out.append((i, float("inf")))
            continue
        score = (series[i] - m) / sd
        if abs(score) >= z:
            out.append((i, round(score, 3)))
    return out


def _selftest() -> bool:
    ok = {}
    # a spike on a flat background
    flat = [0.0] * 40
    flat[20] = 10.0
    a1 = anomalies(flat, window=5, z=3)
    ok["a spike on a flat background is flagged"] = (any(i == 20 for i, _ in a1))
    ok["the flat background itself is not flagged"] = (len(a1) == 1)
    # a smooth ramp: every point matches its local neighbors -> nothing anomalous (local detrending)
    ramp = [float(i) for i in range(40)]
    ok["a smooth ramp has no local anomalies"] = (anomalies(ramp, window=5, z=3) == [])
    # a spike RIDING a ramp is still caught locally (global range would hide it)
    ramp2 = [float(i) for i in range(40)]
    ramp2[20] += 15
    a3 = anomalies(ramp2, window=5, z=3)
    ok["a spike riding a trend is caught locally"] = (any(i == 20 for i, _ in a3))
    # a globally-wide but locally-smooth series stays clean (the whole point vs a global z-score)
    ok["a locally-smooth series is clean despite a wide global range"] = (anomalies(ramp, window=5, z=3) == [])
    # the reported score has the right sign
    ok["the anomaly score is signed (positive spike)"] = (a1[0][1] > 0)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("local_contrast is a library: from local_contrast import anomalies")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
