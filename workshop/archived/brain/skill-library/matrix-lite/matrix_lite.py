"""matrix_lite - the small dense linear algebra several skills each re-implemented (backs the matrix-lite skill;
split out of hac-regression, black-litterman, cov-shrinkage and adf-test).

Lists of lists, pure Python, fine up to ~100 x 100.

    from matrix_lite import matmul, transpose, inv, solve, cholesky, det, identity, eigh
    python matrix_lite.py --selftest
"""
from __future__ import annotations

import math
import random
import sys


def identity(n):
    return [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]


def transpose(a):
    return [list(r) for r in zip(*a)]


def matmul(a, b):
    if len(a[0]) != len(b):
        raise ValueError("shape mismatch")
    bt = transpose(b)
    return [[sum(x * y for x, y in zip(row, col)) for col in bt] for row in a]


def _square(a):
    if not a or any(len(r) != len(a) for r in a):
        raise ValueError("matrix must be square")


def inv(a):
    """Gauss-Jordan with partial pivoting; raises on a singular matrix."""
    _square(a)
    n = len(a)
    m = [list(map(float, r)) + e for r, e in zip(a, identity(n))]
    scale = max(abs(v) for r in a for v in r) or 1.0
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(m[r][c]))
        if abs(m[p][c]) < 1e-12 * scale:
            raise ValueError("matrix is singular")
        m[c], m[p] = m[p], m[c]
        d = m[c][c]
        m[c] = [v / d for v in m[c]]
        for r in range(n):
            if r != c and m[r][c]:
                f = m[r][c]
                m[r] = [x - f * y for x, y in zip(m[r], m[c])]
    return [r[n:] for r in m]


def solve(a, b):
    """x with a x = b (b a vector)."""
    return [sum(x * y for x, y in zip(row, b)) for row in inv(a)]


def cholesky(a):
    """Lower-triangular L with L L' = a; raises if a is not positive definite."""
    _square(a)
    n = len(a)
    L = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1):
            s = a[i][j] - sum(L[i][k] * L[j][k] for k in range(j))
            if i == j:
                if s <= 0:
                    raise ValueError("matrix is not positive definite")
                L[i][i] = math.sqrt(s)
            else:
                L[i][j] = s / L[j][j]
    return L


def det(a):
    _square(a)
    n = len(a)
    m = [list(map(float, r)) for r in a]
    d = 1.0
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(m[r][c]))
        if m[p][c] == 0:
            return 0.0
        if p != c:
            m[c], m[p] = m[p], m[c]
            d = -d
        d *= m[c][c]
        for r in range(c + 1, n):
            f = m[r][c] / m[c][c]
            m[r] = [x - f * y for x, y in zip(m[r], m[c])]
    return d


def eigh(sym, k=None, iters=100, tol=1e-13):
    """Eigen-decomposition of a small SYMMETRIC matrix by cyclic Jacobi rotations.

    Returns (w, V): eigenvalues w sorted descending, V an n x m matrix whose COLUMN j is the unit eigenvector
    for w[j] (m = k if given, else n). Raises ValueError on a non-square or non-symmetric input, or if the
    sweeps do not converge within `iters`. Exact to ~1e-12 for n up to ~60; O(n^3) per sweep, pure Python.
    """
    _square(sym)
    n = len(sym)
    a = [list(map(float, r)) for r in sym]
    scale = max(abs(v) for r in a for v in r) or 1.0
    for i in range(n):
        for j in range(i + 1, n):
            if abs(a[i][j] - a[j][i]) > 1e-9 * scale:
                raise ValueError("matrix is not symmetric")
            a[i][j] = a[j][i] = 0.5 * (a[i][j] + a[j][i])
    v = identity(n)
    frob = math.sqrt(sum(x * x for r in a for x in r)) or 1.0
    for _ in range(iters):
        off = math.sqrt(sum(a[p][q] ** 2 for p in range(n) for q in range(p + 1, n)))
        if off <= tol * frob:
            break
        for p in range(n - 1):
            for q in range(p + 1, n):
                apq = a[p][q]
                if abs(apq) <= 1e-300:
                    continue
                theta = (a[q][q] - a[p][p]) / (2.0 * apq)
                t = (1.0 if theta >= 0 else -1.0) / (abs(theta) + math.sqrt(theta * theta + 1.0))
                c = 1.0 / math.sqrt(t * t + 1.0)
                s = t * c
                for r in range(n):
                    if r != p and r != q:
                        arp, arq = a[r][p], a[r][q]
                        a[r][p] = a[p][r] = c * arp - s * arq
                        a[r][q] = a[q][r] = s * arp + c * arq
                a[p][p] -= t * apq
                a[q][q] += t * apq
                a[p][q] = a[q][p] = 0.0
                for r in range(n):
                    vrp, vrq = v[r][p], v[r][q]
                    v[r][p] = c * vrp - s * vrq
                    v[r][q] = s * vrp + c * vrq
    else:
        off = math.sqrt(sum(a[p][q] ** 2 for p in range(n) for q in range(p + 1, n)))
        if off > 1e3 * tol * frob:
            raise ValueError("Jacobi sweeps did not converge")
    order = sorted(range(n), key=lambda j: -a[j][j])[: (n if k is None else max(0, min(int(k), n)))]
    return [a[j][j] for j in order], [[v[r][j] for j in order] for r in range(n)]


def _close(a, b, tol=1e-9):
    return all(abs(x - y) < tol for ra, rb in zip(a, b) for x, y in zip(ra, rb))


def _selftest() -> bool:
    ok = {}
    rng = random.Random("matrix_lite/selftest")
    A = [[rng.gauss(0, 1) for _ in range(6)] for _ in range(6)]
    ok["A times inv(A) is the identity"] = _close(matmul(A, inv(A)), identity(6))
    x = [rng.gauss(0, 1) for _ in range(6)]
    b = [sum(p * q for p, q in zip(row, x)) for row in A]
    ok["solve recovers x from A x = b"] = all(abs(p - q) < 1e-9 for p, q in zip(solve(A, b), x))
    S = matmul(A, transpose(A))
    L = cholesky(S)
    ok["Cholesky: L L' equals the PD matrix"] = _close(matmul(L, transpose(L)), S)
    ok["det of a known matrix, and det(AB) = det(A) det(B)"] = (abs(det([[2, 1], [1, 3]]) - 5) < 1e-12 and
                                                               abs(det(matmul(A, S)) - det(A) * det(S)) < 1e-6 * abs(det(A) * det(S)))
    try:
        inv([[1, 2], [2, 4]])
        ok["planted bad input (singular matrix) is rejected"] = False
    except ValueError:
        ok["planted bad input (singular matrix) is rejected"] = True
    try:
        cholesky([[1, 2], [2, 1]])
        ok["planted bad input (not positive definite) is rejected"] = False
    except ValueError:
        ok["planted bad input (not positive definite) is rejected"] = True
    w, V = eigh(S)
    rec = matmul(matmul(V, [[w[i] if i == j else 0.0 for j in range(6)] for i in range(6)]), transpose(V))
    try:
        eigh([[1.0, 2.0], [0.5, 1.0]])
        asym_rejected = False
    except ValueError:
        asym_rejected = True
    ok["eigh: V diag(w) V' reconstructs A within 1e-9; planted non-symmetric input rejected"] = (
        _close(rec, S) and _close(matmul(transpose(V), V), identity(6)) and w == sorted(w, reverse=True)
        and asym_rejected)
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
