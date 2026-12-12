"""adf - augmented Dickey-Fuller stationarity test, on its own (backs the adf-test skill; split out of frac-diff).

Regression: diff(x)_t = a [+ b*t] + g*x_{t-1} + sum c_i*diff(x)_{t-i} + e. The t-stat of g is compared with
Dickey-Fuller critical values (NOT normal ones). More negative = more evidence the series mean-reverts.

    from adf import adf
    adf(x, lags=1, trend=False)   # -> {t, crit: {1%, 5%, 10%}, stationary_5pct, n, lags}
    python adf.py --selftest
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True                      # importing a sibling must not leave __pycache__ in its folder
SK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SK / "matrix-lite"))

from matrix_lite import inv as _inv                 # noqa: E402

CRIT = {False: {"1%": -3.43, "5%": -2.86, "10%": -2.57},     # constant only, large sample
        True: {"1%": -3.96, "5%": -3.41, "10%": -3.12}}      # constant + trend


def _t_of(rows, y, idx):
    k = len(rows[0])
    A = [[sum(r[i] * r[j] for r in rows) for j in range(k)] for i in range(k)]
    v = [sum(r[i] * yy for r, yy in zip(rows, y)) for i in range(k)]
    try:
        inv = _inv(A)
    except ValueError:
        raise ValueError("degenerate regression (constant series?)") from None
    beta = [sum(inv[i][j] * v[j] for j in range(k)) for i in range(k)]
    e = [yy - sum(b * q for b, q in zip(beta, r)) for r, yy in zip(rows, y)]
    s2 = sum(q * q for q in e) / (len(y) - k)
    return beta[idx] / math.sqrt(s2 * inv[idx][idx])


def adf(x, lags=1, trend=False):
    x = [float(v) for v in x if v is not None]
    if lags < 0:
        raise ValueError("lags must be >= 0")
    dx = [x[t] - x[t - 1] for t in range(1, len(x))]
    rows, y = [], []
    for t in range(lags, len(dx)):
        rows.append([1.0] + ([float(t)] if trend else []) + [x[t]] + [dx[t - i] for i in range(1, lags + 1)])
        y.append(dx[t])
    if len(y) < 20 + len(rows[0] if rows else []):
        raise ValueError("series too short for an ADF test")
    t = _t_of(rows, y, 2 if trend else 1)
    crit = CRIT[bool(trend)]
    return {"t": t, "crit": crit, "stationary_5pct": t < crit["5%"], "n": len(y), "lags": lags}


def _selftest() -> bool:
    ok = {}
    rng = random.Random("adf/selftest")
    rw, ar, wn = [0.0], [0.0], [rng.gauss(0, 1) for _ in range(800)]
    for _ in range(799):
        rw.append(rw[-1] + rng.gauss(0, 1))
        ar.append(0.5 * ar[-1] + rng.gauss(0, 1))
    ok["random walk is not called stationary"] = not adf(rw)["stationary_5pct"]
    ok["AR(1) with phi 0.5 is stationary"] = adf(ar)["stationary_5pct"]
    ok["white noise is stationary"] = adf(wn, lags=2)["stationary_5pct"]
    trended = [0.05 * i + v for i, v in enumerate(ar)]
    ok["trend-stationary series passes with trend=True"] = adf(trended, trend=True)["stationary_5pct"]
    try:
        adf([1.0] * 100)
        ok["planted bad input (constant series) is rejected"] = False
    except ValueError:
        ok["planted bad input (constant series) is rejected"] = True
    try:
        adf(rw[:15])
        ok["planted bad input (too short) is rejected"] = False
    except ValueError:
        ok["planted bad input (too short) is rejected"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
