"""lagrange - equilibria of a small dynamical system and their stability (backs lagrange-points).

Lagrange (1772) found the five points where a small body co-rotating with two large ones feels no net force:
L1-L3 on the line through the masses are saddles (unstable), while L4/L5 are stable when the mass ratio is
above about 25 (Routh's criterion, from memory - verify), which is why Trojan asteroids collect there. The
method: find where the flow is zero, then read stability from the linearisation (the Jacobian). Here, for
dx/dt = f(x) in 1-3 dimensions:

  * equilibria: damped Newton with a central-difference Jacobian from many seeded starts, deduplicated;
  * stability:  1-D sign of f'(x); 2-D trace/determinant test (det < 0 saddle; det > 0 and tr < 0 stable,
                tr > 0 unstable; tr^2 < 4 det spiral else node, from memory - verify); 3-D eigenvalues from the
                characteristic cubic l^3 - tr l^2 + m2 l - det = 0 (m2 = sum of principal 2x2 minors), solved in
                closed form (one real root by bisection, deflate, quadratic) - no library eigen solver;
  * basins:     integrate the flow forward (RK4) from seeded starts and record which equilibrium each settles on.

    from lagrange import analyse, report
    res = analyse(lambda x: [x[0] * (1 - x[0])], bounds=[(-1, 2)])
    print(report(res))
    python lagrange.py --selftest
"""
from __future__ import annotations

import cmath
import math
import random
import sys


def _call(f, x, dim):
    y = f(list(x))
    if isinstance(y, (int, float)):
        y = [y]
    y = [float(v) for v in y]
    if len(y) != dim:
        raise ValueError(f"f returned {len(y)} values for a {dim}-D state")
    return y


def jacobian(f, x, dim):
    J = [[0.0] * dim for _ in range(dim)]
    for j in range(dim):
        h = 1e-6 * max(1.0, abs(x[j]))
        xp, xm = list(x), list(x)
        xp[j] += h
        xm[j] -= h
        fp, fm = _call(f, xp, dim), _call(f, xm, dim)
        for i in range(dim):
            J[i][j] = (fp[i] - fm[i]) / (2 * h)
    return J


def _solve(A, b):
    n = len(b)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        if abs(M[p][c]) < 1e-14:
            return None
        M[c], M[p] = M[p], M[c]
        for r in range(n):
            if r != c:
                k = M[r][c] / M[c][c]
                for cc in range(c, n + 1):
                    M[r][cc] -= k * M[c][cc]
    return [M[i][n] / M[i][i] for i in range(n)]


def _norm(v):
    return math.sqrt(sum(t * t for t in v))


def newton(f, x0, dim, tol=1e-10, iters=60):
    x = list(x0)
    fx = _call(f, x, dim)
    for _ in range(iters):
        if _norm(fx) < tol:
            return x
        step = _solve(jacobian(f, x, dim), [-v for v in fx])
        if step is None or not all(math.isfinite(s) for s in step):
            return None
        lam = 1.0
        while lam > 1e-4:   # backtracking: accept the first step that reduces |f|
            xn = [a + lam * s for a, s in zip(x, step)]
            fn = _call(f, xn, dim)
            if all(math.isfinite(v) for v in fn) and _norm(fn) < _norm(fx):
                break
            lam /= 2
        else:
            return None
        x, fx = xn, fn
    return x if _norm(fx) < tol * 100 else None


def _eig3(J):
    tr = J[0][0] + J[1][1] + J[2][2]
    m2 = (J[0][0] * J[1][1] - J[0][1] * J[1][0] + J[0][0] * J[2][2] - J[0][2] * J[2][0]
          + J[1][1] * J[2][2] - J[1][2] * J[2][1])
    det = (J[0][0] * (J[1][1] * J[2][2] - J[1][2] * J[2][1]) - J[0][1] * (J[1][0] * J[2][2] - J[1][2] * J[2][0])
           + J[0][2] * (J[1][0] * J[2][1] - J[1][1] * J[2][0]))
    p = lambda l: l ** 3 - tr * l ** 2 + m2 * l - det
    R = 1 + max(abs(tr), abs(m2), abs(det))          # Cauchy bound on root magnitude
    lo, hi = -R, R
    for _ in range(200):
        mid = (lo + hi) / 2
        if (p(lo) < 0) == (p(mid) < 0):
            lo = mid
        else:
            hi = mid
    r = (lo + hi) / 2
    b, c = r - tr, m2 + r * (r - tr)                 # deflate: l^2 + b l + c
    d = cmath.sqrt(b * b - 4 * c)
    return [complex(r), (-b + d) / 2, (-b - d) / 2]


def classify(J, eps=1e-9):
    dim = len(J)
    if dim == 1:
        d = J[0][0]
        kind = "stable" if d < -eps else ("unstable" if d > eps else "degenerate (f'=0)")
        return {"kind": kind, "eig": [complex(d)]}
    if dim == 2:
        tr = J[0][0] + J[1][1]
        det = J[0][0] * J[1][1] - J[0][1] * J[1][0]
        disc = tr * tr - 4 * det
        eig = [(tr + cmath.sqrt(disc)) / 2, (tr - cmath.sqrt(disc)) / 2]
        if det < -eps:
            kind = "saddle"
        elif abs(det) <= eps:
            kind = "degenerate (det=0)"
        elif abs(tr) <= eps:
            kind = "center (neutral)"
        else:
            kind = ("stable " if tr < 0 else "unstable ") + ("spiral" if disc < 0 else "node")
        return {"kind": kind, "eig": eig, "trace": tr, "det": det}
    if dim == 3:
        eig = _eig3(J)
        re_ = [e.real for e in eig]
        cplx = any(abs(e.imag) > 1e-9 for e in eig)
        if any(abs(r) <= eps for r in re_):
            kind = "degenerate (zero eigenvalue real part)"
        elif all(r < 0 for r in re_):
            kind = "stable " + ("spiral" if cplx else "node")
        elif all(r > 0 for r in re_):
            kind = "unstable " + ("spiral" if cplx else "node")
        else:
            kind = "saddle" + ("-focus" if cplx else "")
        return {"kind": kind, "eig": eig}
    raise ValueError("only 1-3 dimensions are supported")


def _rk4(f, x, dim, dt):
    k1 = _call(f, x, dim)
    k2 = _call(f, [a + dt / 2 * b for a, b in zip(x, k1)], dim)
    k3 = _call(f, [a + dt / 2 * b for a, b in zip(x, k2)], dim)
    k4 = _call(f, [a + dt * b for a, b in zip(x, k3)], dim)
    return [a + dt / 6 * (b + 2 * c + 2 * d + e) for a, b, c, d, e in zip(x, k1, k2, k3, k4)]


def analyse(f, bounds, starts: int = 60, basin_starts: int = 40, dt: float = 0.05, steps: int = 800,
            seed="lagrange-points", dedupe: float = 1e-5) -> dict:
    dim = len(bounds)
    if not 1 <= dim <= 3:
        raise ValueError("bounds must give 1-3 dimensions")
    if any(not lo < hi for lo, hi in bounds):
        raise ValueError("each bound must be (low, high) with low < high")
    rng = random.Random(seed)
    draw = lambda: [rng.uniform(lo, hi) for lo, hi in bounds]
    _call(f, draw(), dim)                            # fail fast on a wrong-dimension f
    eqs = []
    for _ in range(starts):
        x = newton(f, draw(), dim)
        if x is None or any(not (lo - 1e-9 <= v <= hi + 1e-9) for v, (lo, hi) in zip(x, bounds)):
            continue
        scale = max(1.0, _norm(x))
        if all(_norm([a - b for a, b in zip(x, e["x"])]) > dedupe * scale for e in eqs):
            eqs.append({"x": x})
    eqs.sort(key=lambda e: e["x"])
    for e in eqs:
        e.update(classify(jacobian(f, e["x"], dim)))
    basins = {i: 0 for i in range(len(eqs))}
    basins["unsettled"] = 0
    for _ in range(basin_starts):
        x = draw()
        try:
            for _ in range(steps):
                x = _rk4(f, x, dim, dt)
                if not all(math.isfinite(v) and abs(v) < 1e12 for v in x):
                    break
        except OverflowError:
            x = [math.inf] * dim
        near = [i for i, e in enumerate(eqs)
                if all(math.isfinite(v) for v in x) and _norm([a - b for a, b in zip(x, e["x"])]) < 1e-3 * max(1, _norm(e["x"]))]
        basins[near[0] if near else "unsettled"] += 1
    return {"dim": dim, "equilibria": eqs, "basins": basins, "basin_starts": basin_starts}


def report(res: dict) -> str:
    lines = [f"{len(res['equilibria'])} equilibria ({res['dim']}-D):"]
    for i, e in enumerate(res["equilibria"]):
        x = ", ".join(f"{v:.5g}" for v in e["x"])
        eig = ", ".join(f"{z.real:.3g}{'' if abs(z.imag) < 1e-9 else f'{z.imag:+.3g}i'}" for z in e["eig"])
        lines.append(f"  [{i}] ({x})  {e['kind']:<22} eigenvalues {eig}   basin {res['basins'][i]}/{res['basin_starts']}")
    lines.append(f"  unsettled starts (cycle, chaos, escape or slow): {res['basins']['unsettled']}/{res['basin_starts']}")
    return "\n".join(lines)


def _selftest() -> bool:
    ok = {}
    rng = random.Random("lagrange-points/selftest")
    seed = rng.random()
    r = analyse(lambda x: [x[0] * (1 - x[0])], [(-0.5, 2)], seed=seed)
    kinds = [(round(e["x"][0], 6), e["kind"]) for e in r["equilibria"]]
    ok["1-D logistic: 0 unstable, 1 stable"] = kinds == [(0.0, "unstable"), (1.0, "stable")]
    r = analyse(lambda x: [x[0] - x[0] ** 3], [(-2, 2)], basin_starts=40, seed=seed)
    eq = r["equilibria"]
    ok["1-D bistable x - x^3: +-1 stable, 0 unstable, and every basin start lands on a stable one"] = (
        [e["kind"] for e in eq] == ["stable", "unstable", "stable"]
        and r["basins"][1] == 0 and r["basins"][0] + r["basins"][2] == 40 and min(r["basins"][0], r["basins"][2]) > 5)
    r = analyse(lambda x: [x[1], -math.sin(x[0]) - 0.5 * x[1]], [(-4, 4), (-2, 2)], basin_starts=20, seed=seed)
    got = {round(e["x"][0], 4): e["kind"] for e in r["equilibria"]}
    ok["2-D damped pendulum: origin stable spiral, +-pi saddles (trace/det test)"] = (
        got == {round(-math.pi, 4): "saddle", 0.0: "stable spiral", round(math.pi, 4): "saddle"})
    s, rho, b = 10.0, 28.0, 8.0 / 3.0
    lor = lambda x: [s * (x[1] - x[0]), x[0] * (rho - x[2]) - x[1], x[0] * x[1] - b * x[2]]
    r = analyse(lor, [(-15, 15), (-15, 15), (0, 40)], starts=40, basin_starts=4, steps=200, seed=seed)
    c = math.sqrt(b * (rho - 1))
    xs = sorted(round(e["x"][0], 4) for e in r["equilibria"])
    ok["3-D Lorenz (rho=28): 3 equilibria at 0 and +-sqrt(b(rho-1)), origin saddle, C+- saddle-focus"] = (
        xs == [round(-c, 4), 0.0, round(c, 4)]
        and sorted(e["kind"] for e in r["equilibria"]) == ["saddle", "saddle-focus", "saddle-focus"])
    J = [[-1.0, 0.0, 0.0], [0.0, -2.0, 0.0], [0.0, 0.0, -3.0]]
    ev = sorted(z.real for z in classify(J)["eig"])
    ok["closed-form 3x3 eigenvalues of diag(-1,-2,-3) are exact and the node is stable"] = (
        all(abs(a - t) < 1e-9 for a, t in zip(ev, [-3, -2, -1])) and classify(J)["kind"] == "stable node")
    r = analyse(lambda x: [1 + x[0] ** 2], [(-5, 5)], basin_starts=5, steps=50, seed=seed)
    ok["planted no-equilibrium system (1 + x^2) returns none, not a fake root"] = r["equilibria"] == []
    try:
        analyse(lambda x: [x[0], x[0]], [(-1, 1)])
        ok["planted wrong-dimension f raises"] = False
    except ValueError:
        ok["planted wrong-dimension f raises"] = True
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
