"""calibration - grade probabilistic forecasts: reliability, calibration slope, favorite-longshot slope, Brier
skill (backs the calibration-check skill).

Portable version of the calibration study: give it forecast probabilities p and realized 0/1 outcomes y and it
returns the reliability table (binned predicted vs realized), the calibration slope (OLS of y on p; ~1 is
calibrated, <1 overconfident), the favorite-longshot slope (OLS of (y-p) on (p-0.5); positive = longshots
overbet), the Brier score, and Brier SKILL vs the climatology forecaster (the base rate). Inside the Autotrade
repo, experiments/prediction_market_calibration.py remains the in-repo, data-harvesting version.

    from calibration import grade
    grade(probs, outcomes)        # -> {calib_slope, fls_slope, brier, brier_skill, reliability, n}
    python calibration.py --selftest
"""
from __future__ import annotations

import sys


def _ols_slope(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx if sxx else 0.0


def grade(p, y, bins: int = 10) -> dict:
    n = len(p)
    if n == 0 or n != len(y):
        raise ValueError("need equal-length, non-empty probs and outcomes")
    brier = sum((pi - yi) ** 2 for pi, yi in zip(p, y)) / n
    base = sum(y) / n
    brier_clim = sum((base - yi) ** 2 for yi in y) / n
    skill = 1 - brier / brier_clim if brier_clim > 0 else 0.0
    rel = []
    for b in range(bins):
        lo, hi = b / bins, (b + 1) / bins
        idx = [i for i in range(n) if lo <= p[i] < hi or (b == bins - 1 and p[i] == 1.0)]
        if idx:
            rel.append({"bin": (round(lo, 2), round(hi, 2)), "n": len(idx),
                        "pred": round(sum(p[i] for i in idx) / len(idx), 4),
                        "real": round(sum(y[i] for i in idx) / len(idx), 4)})
    return {"n": n, "brier": round(brier, 5), "brier_skill": round(skill, 4),
            "calib_slope": round(_ols_slope(p, y), 4),
            "fls_slope": round(_ols_slope([pi - 0.5 for pi in p], [yi - pi for pi, yi in zip(p, y)]), 4),
            "reliability": rel}


def _lcg(seed):
    s = {"v": seed & 0x7FFFFFFF}

    def u():
        s["v"] = (1103515245 * s["v"] + 12345) & 0x7FFFFFFF
        return s["v"] / 0x7FFFFFFF
    return u


def _selftest() -> bool:
    ok = {}
    u = _lcg(7)
    # a calibrated forecaster: outcome drawn true with probability exactly p
    p = [u() for _ in range(6000)]
    y = [1 if u() < pi else 0 for pi in p]
    g = grade(p, y)
    ok["a calibrated forecaster has slope ~1"] = (0.9 < g["calib_slope"] < 1.1)
    ok["and no favorite-longshot bias (~0)"] = (abs(g["fls_slope"]) < 0.1)
    ok["and positive Brier skill vs the base rate"] = (g["brier_skill"] > 0.2)
    # an overconfident forecaster: pushes probabilities toward 0/1 -> slope < 1
    over = [min(1.0, max(0.0, 0.5 + 1.8 * (pi - 0.5))) for pi in p]
    ok["an overconfident forecaster shows slope < 1"] = (grade(over, y)["calib_slope"] < 0.8)
    # the climatology forecaster (always the base rate) has ~zero skill
    base = sum(y) / len(y)
    ok["always-the-base-rate has ~0 skill"] = (abs(grade([base] * len(y), y)["brier_skill"]) < 1e-9)
    ok["Brier is exact on a tiny case: (0.8-1)^2,(0.3-0)^2 -> 0.065"] = (grade([0.8, 0.3], [1, 0])["brier"] == 0.065)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
