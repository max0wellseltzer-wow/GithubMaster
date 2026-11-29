"""hac_regression - OLS with standard errors that survive autocorrelated, overlapping data (backs the hac-regression skill).

Regress returns on a predictor with overlapping windows (e.g. next-10-day return sampled daily) and plain OLS
t-stats lie: neighbouring residuals share 9 of their 10 days, so the effective sample is ~10x smaller than n.
Newey-West HAC (heteroskedasticity- and autocorrelation-consistent) standard errors fix that with a
Bartlett-weighted sum of residual autocovariances out to `lags`. Rule of thumb: lags >= the overlap (h - 1);
the default is the Newey-West plug-in floor(4 * (n/100)^(2/9)), which is TOO SMALL for long overlaps.

    from hac_regression import ols
    fit = ols(y, [x1, x2], lags=9)       # an intercept is added; columns are regressors
    fit["coef"], fit["se_ols"], fit["se_hac"], fit["t_hac"], fit["p_hac"]
    python hac_regression.py --selftest
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from statistics import NormalDist

sys.dont_write_bytecode = True                      # importing a sibling must not leave __pycache__ in its folder
SK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SK / "matrix-lite"))

from matrix_lite import inv                         # noqa: E402


def _inv(a):
    try:
        return inv(a)
    except ValueError:
        raise ValueError("design matrix is singular (a regressor is constant or duplicates another)") from None


def _sandwich(bread, meat):
    k = len(bread)
    tmp = [[sum(bread[i][a] * meat[a][j] for a in range(k)) for j in range(k)] for i in range(k)]
    return [[sum(tmp[i][a] * bread[a][j] for a in range(k)) for j in range(k)] for i in range(k)]


def ols(y, regressors, lags=None, intercept=True) -> dict:
    n = len(y)
    if any(len(col) != n for col in regressors):
        raise ValueError("every regressor must have the same length as y")
    cols = ([[1.0] * n] if intercept else []) + [list(map(float, c)) for c in regressors]
    k = len(cols)
    if n <= k + 1:
        raise ValueError("need more observations than regressors")
    X = [[cols[j][t] for j in range(k)] for t in range(n)]
    xtx = [[sum(X[t][i] * X[t][j] for t in range(n)) for j in range(k)] for i in range(k)]
    xty = [sum(X[t][i] * y[t] for t in range(n)) for i in range(k)]
    bread = _inv(xtx)
    coef = [sum(bread[i][j] * xty[j] for j in range(k)) for i in range(k)]
    e = [y[t] - sum(coef[j] * X[t][j] for j in range(k)) for t in range(n)]
    dof = n / (n - k)
    s2 = sum(v * v for v in e) / (n - k)
    se_ols = [math.sqrt(s2 * bread[i][i]) for i in range(k)]
    L = int(4 * (n / 100) ** (2 / 9)) if lags is None else int(lags)
    if L < 0:
        raise ValueError("lags must be >= 0")
    meat = [[0.0] * k for _ in range(k)]
    for lag in range(0, L + 1):
        w = 1.0 if lag == 0 else 1 - lag / (L + 1)
        for t in range(lag, n):
            ee = e[t] * e[t - lag] * w
            xa, xb = X[t], X[t - lag]
            for i in range(k):
                for j in range(k):
                    meat[i][j] += ee * (xa[i] * xb[j] + (xb[i] * xa[j] if lag else 0.0))
    meat = [[v * dof for v in row] for row in meat]
    cov = _sandwich(bread, meat)
    se_hac = [math.sqrt(max(cov[i][i], 0.0)) for i in range(k)]
    nd = NormalDist()
    t_ols = [c / s if s else float("inf") for c, s in zip(coef, se_ols)]
    t_hac = [c / s if s else float("inf") for c, s in zip(coef, se_hac)]
    ss_tot = sum((v - sum(y) / n) ** 2 for v in y)
    return {"coef": coef, "se_ols": se_ols, "se_hac": se_hac, "t_ols": t_ols, "t_hac": t_hac,
            "p_ols": [2 * (1 - nd.cdf(abs(t))) for t in t_ols], "p_hac": [2 * (1 - nd.cdf(abs(t))) for t in t_hac],
            "lags": L, "n": n, "r2": 1 - sum(v * v for v in e) / ss_tot if ss_tot else float("nan")}


def _overlap_trial(rng, n=250, h=10):
    r = [rng.gauss(0, 1) for _ in range(n + h)]
    y = [sum(r[t + 1:t + 1 + h]) for t in range(n)]                # overlapping forward h-bar returns
    x, z = [], 0.0
    for _ in range(n):
        z = 0.95 * z + rng.gauss(0, 1)                             # persistent predictor, unrelated to y
        x.append(z)
    return y, x


def _selftest() -> bool:
    ok = {}
    rng = random.Random(11)
    x1 = [rng.gauss(0, 1) for _ in range(800)]
    x2 = [rng.gauss(0, 1) for _ in range(800)]
    y = [1.5 + 2.0 * a - 0.7 * b + rng.gauss(0, 0.5) for a, b in zip(x1, x2)]
    f = ols(y, [x1, x2], lags=0)
    ok["recovers known coefficients (1.5, 2.0, -0.7)"] = all(abs(c - t) < 0.06 for c, t in zip(f["coef"], (1.5, 2.0, -0.7)))
    g = ols(y, [x1, x2], lags=5)
    ok["on iid errors HAC and OLS errors agree (ratio 0.85-1.15)"] = all(0.85 < h / o < 1.15 for h, o in zip(g["se_hac"], g["se_ols"]))
    xs = [rng.uniform(-3, 3) for _ in range(1500)]
    yh = [0.5 * a + rng.gauss(0, 0.2 + abs(a)) for a in xs]          # noise grows with |x|
    hw = ols(yh, [xs], lags=0)
    ok["heteroskedastic noise: robust slope error > naive"] = hw["se_hac"][1] > 1.2 * hw["se_ols"][1]

    trials, rej_ols, rej_hac = 200, 0, 0
    for _ in range(trials):
        yy, xx = _overlap_trial(rng)
        fit = ols(yy, [xx], lags=12)
        rej_ols += fit["p_ols"][1] < 0.05
        rej_hac += fit["p_hac"][1] < 0.05
    ok["overlapping returns: OLS over-rejects a true null (> 25% at 5%)"] = rej_ols / trials > 0.25
    ok["overlapping returns: HAC cuts false positives by more than half"] = rej_hac / trials < 0.5 * rej_ols / trials
    try:
        ols(y, [x1, x1])
        ok["planted bad input (duplicate regressor) is rejected"] = False
    except ValueError:
        ok["planted bad input (duplicate regressor) is rejected"] = True
    try:
        ols(y, [x1[:-1]])
        ok["planted bad input (length mismatch) is rejected"] = False
    except ValueError:
        ok["planted bad input (length mismatch) is rejected"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  null predictor vs overlapping 10-bar returns, {trials} trials: OLS false-positive rate "
          f"{rej_ols / trials:.0%}, HAC(12 lags) {rej_hac / trials:.0%} (nominal 5%)")
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
