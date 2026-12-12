"""ledoit_wolf - a covariance matrix you can actually invert (backs the cov-shrinkage skill).

With few observations per asset the sample covariance is noisy, and with fewer observations than assets it is
singular - minimum-variance and risk-parity weights built on it are garbage. Ledoit-Wolf (2004) shrinks it toward
a scaled identity target, delta * m * I + (1 - delta) * S, choosing delta in [0, 1] analytically to minimise
expected Frobenius error. No tuning, no cross-validation.

    from ledoit_wolf import sample_cov, ledoit_wolf
    cov, delta = ledoit_wolf(rows)        # rows = observations (time), columns = assets
    python ledoit_wolf.py --selftest
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True                      # importing a sibling must not leave __pycache__ in its folder
SK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SK / "matrix-lite"))

from matrix_lite import cholesky                    # noqa: E402


def _center(rows):
    n = len(rows)
    if n < 2:
        raise ValueError("need at least 2 observations")
    p = len(rows[0])
    if p < 1 or any(len(r) != p for r in rows):
        raise ValueError("every observation must have the same number of assets (>= 1)")
    mu = [sum(r[j] for r in rows) / n for j in range(p)]
    return [[r[j] - mu[j] for j in range(p)] for r in rows], n, p


def sample_cov(rows):
    X, n, p = _center(rows)
    return [[sum(x[i] * x[j] for x in X) / n for j in range(p)] for i in range(p)]


def ledoit_wolf(rows):
    """Return (shrunk covariance, delta). Uses the 1/n (MLE) sample covariance, as in the paper."""
    X, n, p = _center(rows)
    S = [[sum(x[i] * x[j] for x in X) / n for j in range(p)] for i in range(p)]
    m = sum(S[i][i] for i in range(p)) / p
    d2 = sum((S[i][j] - (m if i == j else 0.0)) ** 2 for i in range(p) for j in range(p)) / p
    b2bar = 0.0
    for x in X:
        b2bar += sum((x[i] * x[j] - S[i][j]) ** 2 for i in range(p) for j in range(p)) / p
    b2bar /= n * n
    b2 = min(b2bar, d2)
    delta = b2 / d2 if d2 > 0 else 1.0
    cov = [[delta * (m if i == j else 0.0) + (1 - delta) * S[i][j] for j in range(p)] for i in range(p)]
    return cov, delta


def is_positive_definite(a) -> bool:
    """Cholesky attempt (matrix_lite.cholesky); True when every pivot is comfortably positive (> 1e-10 * max diag)."""
    scale = max(a[i][i] for i in range(len(a))) or 1.0
    try:
        L = cholesky(a)
    except ValueError:
        return False
    return all(L[i][i] * L[i][i] > 1e-10 * scale for i in range(len(a)))


def frobenius(a, b):
    return math.sqrt(sum((a[i][j] - b[i][j]) ** 2 for i in range(len(a)) for j in range(len(a))))


def _draw(rng, n, p, rho=0.3):
    """n draws from a one-factor model: true cov = rho on off-diagonals, 1 on diagonal."""
    rows = []
    for _ in range(n):
        f = rng.gauss(0, 1)
        rows.append([math.sqrt(rho) * f + math.sqrt(1 - rho) * rng.gauss(0, 1) for _ in range(p)])
    true = [[1.0 if i == j else rho for j in range(p)] for i in range(p)]
    return rows, true


def _selftest() -> bool:
    ok = {}
    rng = random.Random(5)
    rows, true = _draw(rng, 15, 25)                     # fewer observations than assets
    S = sample_cov(rows)
    C, d = ledoit_wolf(rows)
    ok["n < p: sample covariance is singular, shrunk one is invertible"] = (not is_positive_definite(S)) and is_positive_definite(C)
    ok["shrinkage intensity is in [0, 1]"] = 0 <= d <= 1
    wins, trials, gain = 0, 30, []
    for _ in range(trials):
        r, t = _draw(rng, 40, 20)
        es, el = frobenius(sample_cov(r), t), frobenius(ledoit_wolf(r)[0], t)
        wins += el < es
        gain.append(1 - el / es)
    ok["one-factor truth (target mis-shaped): shrinking still cuts mean error"] = sum(gain) / len(gain) > 0.05 and wins > trials / 2
    iid_wins = 0
    for _ in range(trials):
        r, t = _draw(rng, 40, 20, rho=0.0)
        iid_wins += frobenius(ledoit_wolf(r)[0], t) < frobenius(sample_cov(r), t)
    ok["identity-shaped truth (target right): shrunk wins >= 29 of 30"] = iid_wins >= 29
    r_big, _ = _draw(rng, 3000, 5)
    _, d_big = ledoit_wolf(r_big)
    r_small, _ = _draw(rng, 30, 5)
    _, d_small = ledoit_wolf(r_small)
    ok["more data means less shrinkage"] = d_big < d_small and d_big < 0.05
    sym = all(abs(C[i][j] - C[j][i]) < 1e-15 for i in range(25) for j in range(25))
    ok["the shrunk matrix is symmetric and keeps the average variance"] = sym and abs(
        sum(C[i][i] for i in range(25)) - sum(S[i][i] for i in range(25))) < 1e-9
    iid = [[rng.gauss(0, 2) for _ in range(4)] for _ in range(20)]
    ok["planted check: a non-PD matrix is detected"] = not is_positive_definite([[1, 2], [2, 1]]) and is_positive_definite([[2, 1], [1, 2]])
    try:
        ledoit_wolf([[1, 2, 3], [4, 5]])
        ok["planted bad input (ragged rows) is rejected"] = False
    except ValueError:
        ok["planted bad input (ragged rows) is rejected"] = True
    _ = iid
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  25 assets, 15 observations: delta {d:.3f}; 20 assets, 40 obs, one-factor truth: shrunk beat sample in "
          f"{wins}/{trials} trials, mean error cut {sum(gain) / len(gain):.0%}; identity truth: {iid_wins}/{trials}; "
          f"5 assets, 3000 obs: delta {d_big:.4f}")
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
