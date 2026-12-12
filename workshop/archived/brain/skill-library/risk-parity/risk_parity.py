"""Risk-parity portfolio weights from a covariance matrix, pure standard library.

Equal-dollar weights let the most volatile asset dominate portfolio risk.
Risk parity sizes positions by risk instead: (a) inverse-volatility weights
w_i ~ 1/sigma_i ignore correlations, and (b) equal-risk-contribution (ERC)
weights make every asset contribute the same share of portfolio volatility,
RC_i = w_i * (S w)_i / sigma_p, accounting for correlations. ERC is solved by
cyclical coordinate descent on the convex problem
min 0.5 x'Sx - sum_i b_i ln x_i (each coordinate update is the positive root of
a quadratic, so iterates stay strictly positive), then normalized to sum to 1.
All weights are long-only and sum to 1. Covariances are validated: a
non-square, non-symmetric or non-positive-diagonal matrix is rejected, and ERC
additionally requires positive definiteness (checked by Cholesky). A helper
builds the sample covariance from return series. Remember that covariances are
estimated with error; the weights inherit it.

Usage:
    from risk_parity import inverse_vol_weights, erc_weights, risk_contributions, covariance
    S = covariance([rets_a, rets_b, rets_c])   # one return list per asset
    inverse_vol_weights(S)                      # -> [w1, w2, w3]
    w = erc_weights(S); risk_contributions(S, w)  # -> {vol, rc, pct}
    python risk_parity.py --selftest
"""

import math
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True                      # importing a sibling must not leave __pycache__ in its folder
SK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SK / "matrix-lite"))

from matrix_lite import cholesky                    # noqa: E402


def validate_cov(cov, tol=1e-10):
    """Return cov as a list of float lists or raise ValueError."""
    if not isinstance(cov, (list, tuple)) or not cov:
        raise ValueError("covariance must be a non-empty list of lists")
    n = len(cov)
    S = []
    for row in cov:
        if not isinstance(row, (list, tuple)) or len(row) != n:
            raise ValueError("covariance must be square (n x n)")
        S.append([float(x) for x in row])
    for i in range(n):
        for j in range(n):
            if math.isnan(S[i][j]) or math.isinf(S[i][j]):
                raise ValueError("covariance contains NaN/inf")
    for i in range(n):
        if not S[i][i] > 0.0:
            raise ValueError("covariance diagonal must be positive (asset %d)" % i)
        for j in range(i + 1, n):
            scale = math.sqrt(S[i][i] * S[j][j])
            if abs(S[i][j] - S[j][i]) > tol * max(1.0, scale):
                raise ValueError("covariance is not symmetric at (%d,%d)" % (i, j))
    return S


def _cholesky_ok(S):
    try:
        L = cholesky(S)
    except ValueError:
        return False
    return all(L[i][i] * L[i][i] > 1e-14 * S[i][i] for i in range(len(S)))


def _matvec(S, w):
    return [sum(S[i][j] * w[j] for j in range(len(w))) for i in range(len(S))]


def portfolio_vol(cov, w):
    S = validate_cov(cov)
    Sw = _matvec(S, w)
    return math.sqrt(max(0.0, sum(w[i] * Sw[i] for i in range(len(w)))))


def risk_contributions(cov, w):
    """Risk contributions RC_i = w_i (S w)_i / sigma_p (they sum to sigma_p).

    Returns {vol, rc, pct} where pct = RC_i / sigma_p sums to 1."""
    S = validate_cov(cov)
    if len(w) != len(S):
        raise ValueError("weights length does not match covariance")
    Sw = _matvec(S, w)
    var = sum(w[i] * Sw[i] for i in range(len(w)))
    vol = math.sqrt(max(0.0, var))
    if vol <= 0.0:
        raise ValueError("portfolio variance is zero")
    rc = [w[i] * Sw[i] / vol for i in range(len(w))]
    return {"vol": vol, "rc": rc, "pct": [x / vol for x in rc]}


def inverse_vol_weights(cov):
    """w_i proportional to 1/sqrt(S_ii); long-only, sums to 1."""
    S = validate_cov(cov)
    inv = [1.0 / math.sqrt(S[i][i]) for i in range(len(S))]
    tot = sum(inv)
    return [x / tot for x in inv]


def erc_weights(cov, budgets=None, tol=1e-12, max_iter=10000):
    """Equal-risk-contribution weights (or risk-budget weights if budgets given).

    Cyclical coordinate descent on min 0.5 x'Sx - sum b_i ln x_i; the
    minimizer has x_i (S x)_i = b_i, so after normalizing, risk shares equal
    the budgets. Long-only, sums to 1. Raises ValueError if S is not
    positive definite or the solver does not converge."""
    S = validate_cov(cov)
    n = len(S)
    if not _cholesky_ok(S):
        raise ValueError("covariance is not positive definite")
    if budgets is None:
        b = [1.0 / n] * n
    else:
        if len(budgets) != n or any(not x > 0 for x in budgets):
            raise ValueError("budgets must be n positive numbers")
        tb = float(sum(budgets))
        b = [x / tb for x in budgets]
    x = inverse_vol_weights(S)
    for _ in range(max_iter):
        moved = 0.0
        for i in range(n):
            c = sum(S[i][j] * x[j] for j in range(n) if j != i)
            new = (-c + math.sqrt(c * c + 4.0 * S[i][i] * b[i])) / (2.0 * S[i][i])
            moved = max(moved, abs(new - x[i]) / max(new, 1e-300))
            x[i] = new
        if moved < tol:
            break
    else:
        raise ValueError("ERC solver did not converge")
    tot = sum(x)
    return [v / tot for v in x]


def covariance(series):
    """Sample covariance (n-1 denominator) from a list of per-asset return lists."""
    if not series or any(len(s) != len(series[0]) for s in series):
        raise ValueError("series must be non-empty and equal length")
    T = len(series[0])
    if T < 2:
        raise ValueError("need at least 2 observations")
    means = [sum(s) / T for s in series]
    k = len(series)
    S = [[0.0] * k for _ in range(k)]
    for i in range(k):
        for j in range(i, k):
            v = sum((series[i][t] - means[i]) * (series[j][t] - means[j]) for t in range(T)) / (T - 1)
            S[i][j] = S[j][i] = v
    return S


def _selftest():
    results = []

    def check(desc, ok):
        results.append(bool(ok))
        print(("PASS " if ok else "FAIL ") + desc)

    vols = [0.10, 0.20, 0.35, 0.15]
    corr = [[1.0, 0.6, 0.2, -0.3],
            [0.6, 1.0, 0.4, 0.1],
            [0.2, 0.4, 1.0, 0.5],
            [-0.3, 0.1, 0.5, 1.0]]
    S = [[corr[i][j] * vols[i] * vols[j] for j in range(4)] for i in range(4)]
    w = erc_weights(S)
    rc = risk_contributions(S, w)
    spread = max(rc["pct"]) - min(rc["pct"])
    check("ERC risk shares equal on correlated 4-asset cov (max-min %.1e < 1e-9)" % spread,
          spread < 1e-9)
    check("ERC weights long-only and sum to 1 (sum %.15f)" % sum(w),
          all(x > 0 for x in w) and abs(sum(w) - 1.0) < 1e-12)
    check("risk contributions sum to portfolio vol sqrt(w'Sw)",
          abs(sum(rc["rc"]) - rc["vol"]) < 1e-12 and abs(rc["vol"] - portfolio_vol(S, w)) < 1e-15)
    D = [[vols[i] ** 2 if i == j else 0.0 for j in range(4)] for i in range(4)]
    we, wi = erc_weights(D), inverse_vol_weights(D)
    check("diagonal cov: ERC equals inverse-vol (max diff %.1e)" % max(abs(a - b) for a, b in zip(we, wi)),
          max(abs(a - b) for a, b in zip(we, wi)) < 1e-10)
    S2 = [[0.04, -0.018], [-0.018, 0.09]]
    check("2 assets, any correlation: ERC equals inverse-vol [0.6, 0.4]",
          all(abs(a - b) < 1e-10 for a, b in zip(erc_weights(S2), [0.6, 0.4])))
    wb = erc_weights(S, budgets=[4, 3, 2, 1])
    pb = risk_contributions(S, wb)["pct"]
    check("risk budgets 40/30/20/10 achieved (max err %.1e)" % max(abs(pb[i] - [0.4, 0.3, 0.2, 0.1][i]) for i in range(4)),
          max(abs(pb[i] - [0.4, 0.3, 0.2, 0.1][i]) for i in range(4)) < 1e-9)
    C = covariance([[1.0, 2.0, 3.0, 4.0], [2.0, 4.0, 6.0, 9.0]])
    check("covariance helper matches hand values [[5/3, 23/6], [23/6, 107/12]]",
          abs(C[0][0] - 5.0 / 3.0) < 1e-12 and abs(C[0][1] - 23.0 / 6.0) < 1e-12
          and abs(C[1][0] - 23.0 / 6.0) < 1e-12 and abs(C[1][1] - 107.0 / 12.0) < 1e-12)
    rng = random.Random(5)
    series = [[rng.gauss(0, s) for _ in range(400)] for s in (0.01, 0.02, 0.03)]
    Ce = covariance(series)
    we3 = erc_weights(Ce)
    pe = risk_contributions(Ce, we3)["pct"]
    check("ERC on sampled covariance: risk shares within 1e-9 of 1/3", max(abs(x - 1.0 / 3) for x in pe) < 1e-9)
    bad = [
        ("non-square", [[1.0, 0.1], [0.1, 1.0, 0.0]]),
        ("non-symmetric", [[1.0, 0.2], [0.1, 1.0]]),
        ("non-positive diagonal", [[1.0, 0.0], [0.0, 0.0]]),
    ]
    for name, M in bad:
        try:
            inverse_vol_weights(M)
            ok = False
        except ValueError:
            ok = True
        check("rejects %s covariance" % name, ok)
    try:
        erc_weights([[1.0, 2.0], [2.0, 1.0]])
        ok = False
    except ValueError:
        ok = True
    check("ERC rejects a symmetric but not positive-definite matrix", ok)
    return all(results)


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("usage: python risk_parity.py [--selftest]  (import the functions for real use)")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
