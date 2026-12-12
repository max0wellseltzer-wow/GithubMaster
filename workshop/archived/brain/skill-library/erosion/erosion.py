"""erosion - detect a slow monotone drift worn in a little at a time, not a single jump (backs erosion).

Fascination: geological erosion. A cliff doesn't fall in one event - it is worn down by countless small forces
whose direction is consistent even though any single step is lost in noise. Metrics erode the same way: a
latency creeping up, an edge decaying, a quality slipping - no alarming jump, just a persistent downhill. The
Mann-Kendall test is built exactly for this: it ignores magnitude and asks whether the MONOTONE direction of
change is consistent beyond chance. Pure stdlib, nonparametric.

    from erosion import mann_kendall
    python erosion.py --selftest   # 6/6; a slow drift is caught, flat noise is not called a trend
"""
from __future__ import annotations

import sys


def mann_kendall(series) -> dict:
    """Nonparametric monotone-trend test. Returns the trend direction, Kendall's tau, the normalized Z, and
    whether it is significant (|Z| > 1.96, ~p<0.05). Robust to outliers and distribution (it uses only the
    sign of every pairwise change, not the size)."""
    x = [float(v) for v in series]
    n = len(x)
    if n < 4:
        return {"trend": "too short (need >= 4)", "n": n, "significant": False}
    S = 0
    for i in range(n - 1):
        for j in range(i + 1, n):
            S += (x[j] > x[i]) - (x[j] < x[i])
    var = n * (n - 1) * (2 * n + 5) / 18.0
    if S > 0:
        Z = (S - 1) / var ** 0.5
    elif S < 0:
        Z = (S + 1) / var ** 0.5
    else:
        Z = 0.0
    tau = S / (n * (n - 1) / 2)
    sig = abs(Z) > 1.96
    trend = "increasing" if (sig and S > 0) else "decreasing" if (sig and S < 0) else "no trend"
    return {"trend": trend, "S": S, "tau": round(tau, 4), "Z": round(Z, 4), "significant": sig, "n": n}


def _lcg(seed):
    s = {"v": seed & 0x7FFFFFFF}

    def g():
        s["v"] = (1103515245 * s["v"] + 12345) & 0x7FFFFFFF
        return s["v"] / 0x7FFFFFFF - 0.5
    return g


def _selftest() -> bool:
    ok = {}
    g = _lcg(1)
    # a slow upward drift buried in noise (the drift per step is smaller than the noise)
    up = [0.05 * i + g() for i in range(60)]
    r = mann_kendall(up)
    ok["a slow upward drift is detected as increasing"] = (r["trend"] == "increasing" and r["significant"])
    # the same downhill
    down = [-0.05 * i + g() for i in range(60)]
    ok["a slow downward drift is detected as decreasing"] = (mann_kendall(down)["trend"] == "decreasing")
    # flat noise: no monotone trend
    flat = [g() for _ in range(60)]
    rf = mann_kendall(flat)
    ok["flat noise is NOT called a trend"] = (rf["trend"] == "no trend" and not rf["significant"])
    ok["tau is positive for an uphill series"] = (r["tau"] > 0)
    ok["tau is bounded in [-1, 1]"] = (-1 <= r["tau"] <= 1)
    ok["too-short series is reported, not guessed"] = (mann_kendall([1, 2])["significant"] is False)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  uphill tau={r['tau']} Z={r['Z']}; flat tau={rf['tau']}")
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("erosion is a library: from erosion import mann_kendall")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
