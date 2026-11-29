"""nelder_mead - derivative-free Nelder-Mead simplex minimizer, pure stdlib (backs the nelder-mead skill).

Split out of garch-vol/garch.py and hawkes/hawkes.py, which each carried their own copy. The two copies
differ in two rules, so both are parameters here and each caller passes its own settings:

    x_tol          None -> stop as soon as the f-spread test passes (hawkes);
                   a number -> ALSO require every simplex vertex within x_tol of the best (garch: 1e-6).
    outside_contraction
                   True  -> contract toward the reflected point when it beats the worst, accept the
                            contraction only if it beats min(f_reflected, f_worst) (garch);
                   False -> always contract toward the worst, accept if it beats f_worst (hawkes).

    from nelder_mead import nelder_mead
    x, fx = nelder_mead(f, x0, step=0.5, tol=1e-9, max_iter=2000)   # f: list -> float; returns (list, float)
    python nelder_mead.py --selftest

Stopping: f-spread |f_worst - f_best| <= tol * (1 + |f_best|) (plus the x_tol spread when set), or max_iter
iterations. The initial simplex is x0 plus x0 + step*e_i for each axis i. Unconstrained: reparametrize
(exp, logistic) for bounds. It finds A local minimum - restart from several points on a bumpy surface.
"""
from __future__ import annotations

import math
import sys


def nelder_mead(f, x0, step=0.5, tol=1e-9, max_iter=2000, x_tol=None, outside_contraction=True):
    """Minimize f over R^n from x0. Returns (best point as a list, f at it)."""
    n = len(x0)
    pts = [list(x0)]
    for i in range(n):
        x = list(x0)
        x[i] += step
        pts.append(x)
    vals = [f(p) for p in pts]
    for _ in range(max_iter):
        order = sorted(range(n + 1), key=lambda k: vals[k])
        pts = [pts[k] for k in order]
        vals = [vals[k] for k in order]
        if abs(vals[-1] - vals[0]) <= tol * (1.0 + abs(vals[0])):
            if x_tol is None:
                break
            spread = max(abs(pts[k][j] - pts[0][j]) for k in range(1, n + 1) for j in range(n))
            if spread < x_tol:
                break
        cen = [sum(pts[k][j] for k in range(n)) / n for j in range(n)]
        worst = pts[-1]
        xr = [cen[j] + (cen[j] - worst[j]) for j in range(n)]
        fr = f(xr)
        if fr < vals[0]:
            xe = [cen[j] + 2.0 * (cen[j] - worst[j]) for j in range(n)]
            fe = f(xe)
            if fe < fr:
                pts[-1], vals[-1] = xe, fe
            else:
                pts[-1], vals[-1] = xr, fr
        elif fr < vals[-2]:
            pts[-1], vals[-1] = xr, fr
        else:
            if outside_contraction and fr < vals[-1]:
                xc = [cen[j] + 0.5 * (xr[j] - cen[j]) for j in range(n)]
            else:
                xc = [cen[j] + 0.5 * (worst[j] - cen[j]) for j in range(n)]
            fc = f(xc)
            if fc < (min(fr, vals[-1]) if outside_contraction else vals[-1]):
                pts[-1], vals[-1] = xc, fc
            else:
                best = pts[0]
                for k in range(1, n + 1):
                    pts[k] = [best[j] + 0.5 * (pts[k][j] - best[j]) for j in range(n)]
                    vals[k] = f(pts[k])
    k = min(range(n + 1), key=lambda i: vals[i])
    return pts[k], vals[k]


def _selftest() -> bool:
    ok = []

    def check(desc, cond):
        ok.append(bool(cond))
        print(("PASS " if cond else "FAIL ") + desc)

    rosen = lambda p: (1 - p[0]) ** 2 + 100 * (p[1] - p[0] ** 2) ** 2
    x, fx = nelder_mead(rosen, [-1.2, 1.0], x_tol=1e-6)
    check("Rosenbrock from (-1.2, 1): minimum (1, 1) found (got %.6f, %.6f; f=%.2e)" % (x[0], x[1], fx),
          abs(x[0] - 1) < 1e-3 and abs(x[1] - 1) < 1e-3 and fx < 1e-8)
    x2, _ = nelder_mead(rosen, [-1.2, 1.0], max_iter=800, outside_contraction=False)
    check("Rosenbrock, inside-contraction variant also reaches (1, 1) (got %.4f, %.4f)" % tuple(x2),
          abs(x2[0] - 1) < 1e-2 and abs(x2[1] - 1) < 1e-2)
    quad = lambda p: sum((v - i) ** 2 for i, v in enumerate(p))
    x, fx = nelder_mead(quad, [5.0, -2.0, 7.0, 0.5], max_iter=5000, x_tol=1e-8)
    check("4-d quadratic: minimum (0, 1, 2, 3) within 1e-4 (max err %.1e)" % max(abs(v - i) for i, v in enumerate(x)),
          max(abs(v - i) for i, v in enumerate(x)) < 1e-4)
    calls = [0]

    def counted(p):
        calls[0] += 1
        return rosen(p)
    nelder_mead(counted, [-1.2, 1.0], max_iter=5)
    check("max_iter caps the work (5 iterations -> %d evaluations <= 3 + 5*4)" % calls[0], calls[0] <= 23)
    x, fx = nelder_mead(lambda p: abs(p[0] - 2.5), [0.0], x_tol=1e-9)
    check("1-d non-smooth |x - 2.5|: minimum found (got %.8f)" % x[0], abs(x[0] - 2.5) < 1e-6)
    a = nelder_mead(rosen, [2.0, 2.0])
    b = nelder_mead(rosen, [2.0, 2.0])
    check("deterministic: same input -> identical output", a == b)
    nanf = lambda p: float("nan") if p[0] > 0.3 else (p[0] + 1.0) ** 2
    x, fx = nelder_mead(nanf, [0.0], max_iter=200)
    check("planted bad objective (NaN region): returns a finite best value, never the NaN (f=%.3g)" % fx,
          math.isfinite(fx) and x[0] <= 0.3)
    print("  %d/%d checks passed" % (sum(ok), len(ok)))
    return all(ok)


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
