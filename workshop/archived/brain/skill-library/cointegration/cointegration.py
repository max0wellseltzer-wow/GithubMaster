"""cointegration - an honest pairs test: is the spread between two series actually mean-reverting? (backs cointegration).

Two prices that wander together are NOT the same as two prices tied together. Regress one random walk on an
unrelated one and you'll often get a high R^2 - the classic spurious regression. Engle-Granger asks the right
question: (1) fit y = a + b*x (b is the hedge ratio), (2) run an augmented Dickey-Fuller test on the residual
spread - if the spread is stationary (its ADF t-stat is below the Engle-Granger critical value, NOT the plain
Dickey-Fuller one), the pair is cointegrated. It also reports the spread's mean-reversion half-life. Paper-only
research; in-sample - a relationship that held can break. Pure stdlib.

    from cointegration import engle_granger
    engle_granger(y, x, lags=1)   # -> {hedge_ratio, adf_t, crit_5pct, cointegrated, half_life, r2}
    python cointegration.py --selftest
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True                      # importing a sibling must not leave __pycache__ in its folder
SK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SK / "matrix-lite"))

from matrix_lite import inv                         # noqa: E402

# MacKinnon (2010) asymptotic Engle-Granger critical values, 2 variables, constant in the cointegrating regression.
EG_CRIT = {"1%": -3.90, "5%": -3.34, "10%": -3.04}


def _solve(A, b):
    """Solve A x = b via matrix_lite.inv; also returns A^-1."""
    try:
        ai = inv(A)
    except ValueError:
        raise ValueError("singular regression matrix") from None
    return [sum(x * float(y) for x, y in zip(row, b)) for row in ai], ai


def _ols(X, y):
    """OLS with standard errors. X: list of rows (include a 1 column for an intercept)."""
    k = len(X[0])
    XtX = [[sum(r[i] * r[j] for r in X) for j in range(k)] for i in range(k)]
    Xty = [sum(r[i] * yy for r, yy in zip(X, y)) for i in range(k)]
    beta, inv = _solve(XtX, Xty)
    resid = [yy - sum(b * v for b, v in zip(beta, r)) for r, yy in zip(X, y)]
    dof = len(y) - k
    s2 = sum(e * e for e in resid) / dof
    se = [math.sqrt(max(s2 * inv[i][i], 0.0)) for i in range(k)]
    return beta, se, resid


def adf_t(series, lags: int = 1) -> float:
    """ADF t-stat (no constant - for a zero-mean residual) on: d e_t = g*e_{t-1} + sum phi_i d e_{t-i}."""
    d = [series[t] - series[t - 1] for t in range(1, len(series))]
    X, y = [], []
    for t in range(lags, len(d)):
        X.append([series[t]] + [d[t - i] for i in range(1, lags + 1)])     # series[t] is e_{t} lagged vs d[t]=e_{t+1}-e_t
        y.append(d[t])
    beta, se, _ = _ols(X, y)
    return beta[0] / se[0]


def engle_granger(y, x, lags: int = 1) -> dict:
    if len(y) != len(x) or len(y) < 30:
        raise ValueError("need two equal-length series of at least 30 points")
    beta, _, resid = _ols([[1.0, xi] for xi in x], y)
    ybar = sum(y) / len(y)
    r2 = 1 - sum(e * e for e in resid) / sum((yy - ybar) ** 2 for yy in y)
    t = adf_t(resid, lags)
    # half-life of the spread: d e_t = lam * e_{t-1}  ->  half-life = -ln 2 / lam
    lam_beta, _, _ = _ols([[resid[i - 1]] for i in range(1, len(resid))],
                          [resid[i] - resid[i - 1] for i in range(1, len(resid))])
    lam = lam_beta[0]
    return {"hedge_ratio": round(beta[1], 4), "intercept": round(beta[0], 4), "r2": round(r2, 4),
            "adf_t": round(t, 3), "crit_5pct": EG_CRIT["5%"], "cointegrated": t < EG_CRIT["5%"],
            "half_life": round(-math.log(2) / lam, 2) if lam < 0 else None}


def _walk(n, rng):
    s, out = 0.0, []
    for _ in range(n):
        s += rng.gauss(0, 1)
        out.append(s)
    return out


def _selftest() -> bool:
    ok = {}
    hits, hedge_ok, hl_ok = 0, 0, 0
    for seed in range(10):
        rng = random.Random(seed)
        x = _walk(500, rng)
        e, prev = [], 0.0
        for _ in range(500):
            prev = 0.5 * prev + rng.gauss(0, 1)                # a stationary AR(1) spread
            e.append(prev)
        y = [2.0 * xi + 5 + ei for xi, ei in zip(x, e)]
        r = engle_granger(y, x)
        hits += r["cointegrated"]
        hedge_ok += abs(r["hedge_ratio"] - 2.0) < 0.05
        hl_ok += r["half_life"] is not None and 0.3 < r["half_life"] < 3
    ok["a truly cointegrated pair is detected (>= 9/10 seeds)"] = (hits >= 9)
    ok["the hedge ratio is recovered (~2.0)"] = (hedge_ok >= 9)
    ok["the spread half-life is short and finite (AR 0.5 -> ~1 period)"] = (hl_ok >= 9)
    false_pos, high_r2 = 0, 0
    for seed in range(100, 110):
        rng = random.Random(seed)
        a, b = _walk(500, rng), _walk(500, rng)                 # two INDEPENDENT random walks
        r = engle_granger(a, b)
        false_pos += r["cointegrated"]
        high_r2 += r["r2"] > 0.3
    ok["independent random walks are NOT called cointegrated (<= 2/10)"] = (false_pos <= 2)
    ok["...even though spurious regression often shows a sizable R^2"] = (high_r2 >= 3)
    bad = False
    try:
        engle_granger([1.0] * 10, [2.0] * 10)
    except ValueError:
        bad = True
    ok["too-short series are rejected"] = bad
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  cointegrated detected {hits}/10; spurious false positives {false_pos}/10 (R^2>0.3 in {high_r2}/10)")
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
