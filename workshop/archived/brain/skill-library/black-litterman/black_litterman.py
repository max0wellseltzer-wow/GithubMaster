"""black_litterman - blend "what the market implies" with your own views, weighted by confidence (backs the black-litterman skill).

Mean-variance optimisers fed raw expected returns produce extreme, unstable portfolios. Black-Litterman starts from
the returns the market portfolio implies (reverse optimisation, pi = delta * Sigma * w_mkt) and moves them only as far
as your views and their confidence justify:
    mu = [ (tau Sigma)^-1 + P' Omega^-1 P ]^-1 [ (tau Sigma)^-1 pi + P' Omega^-1 Q ]
P (k x n) picks the assets in each view, Q (k) is the view's expected return, Omega (k x k, diagonal) its uncertainty.
Default Omega = diag(P tau Sigma P') (He-Litterman), scaled by 1/confidence.

    from black_litterman import implied_returns, posterior, weights
    pi = implied_returns(Sigma, w_mkt, delta=2.5)
    mu = posterior(Sigma, pi, P=[[1, -1, 0]], Q=[0.02], tau=0.05, confidence=[1.0])
    w = weights(Sigma, mu, delta=2.5)          # unconstrained mean-variance weights
    python black_litterman.py --selftest
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True                      # importing a sibling must not leave __pycache__ in its folder
SK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SK / "matrix-lite"))

from matrix_lite import inv as _inv                 # noqa: E402  (Gauss-Jordan, raises "matrix is singular")
from matrix_lite import solve as _solve             # noqa: E402


def _mm(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(len(b))) for j in range(len(b[0]))] for i in range(len(a))]


def _mv(a, v):
    return [sum(x * y for x, y in zip(row, v)) for row in a]


def _t(a):
    return [list(r) for r in zip(*a)]


def _square(S, n=None):
    if any(len(r) != len(S) for r in S) or (n is not None and len(S) != n):
        raise ValueError("Sigma must be square and match the number of assets")


def implied_returns(Sigma, w_mkt, delta=2.5):
    _square(Sigma, len(w_mkt))
    return [delta * v for v in _mv(Sigma, w_mkt)]


def posterior(Sigma, pi, P=None, Q=None, tau=0.05, confidence=None, Omega=None):
    n = len(pi)
    _square(Sigma, n)
    if not P:
        return list(pi)
    if len(P) != len(Q) or any(len(row) != n for row in P):
        raise ValueError("P must be k x n and Q must have k entries")
    tS = [[tau * v for v in row] for row in Sigma]
    if Omega is None:
        conf = confidence or [1.0] * len(P)
        if any(c <= 0 for c in conf):
            raise ValueError("confidence must be > 0")
        base = _mm(_mm(P, tS), _t(P))
        Omega = [[base[i][i] / conf[i] if i == j else 0.0 for j in range(len(P))] for i in range(len(P))]
    tSi, Oi = _inv(tS), _inv(Omega)
    Pt = _t(P)
    A = [[x + y for x, y in zip(r1, r2)] for r1, r2 in zip(tSi, _mm(_mm(Pt, Oi), P))]
    b = [x + y for x, y in zip(_mv(tSi, pi), _mv(_mm(Pt, Oi), Q))]
    return _mv(_inv(A), b)


def weights(Sigma, mu, delta=2.5):
    return [v / delta for v in _mv(_inv(Sigma), mu)]


# --- entropy pooling (merged from entropy-pooling, added 2026-10-16) -------------------------------------------------
# Meucci (2008) "Fully Flexible Views" (from memory - verify). Black-Litterman's complement: instead of moving the mean
# vector, reweight S scenarios. Posterior q minimises KL(q||p) s.t. A q = b, G q <= h, sum q = 1. Dual solution
# q_s ∝ p_s exp(-sum_k theta_k m_ks); theta = (lambda, nu >= 0) minimises F = ln Z(theta) + theta'(b, h), convex;
# grad F = (b, h) - M q, Hessian = Cov_q(M). Solved by damped projected Newton (inequality multipliers boxed at >= 0).

def _ep_rows(scenarios, views, A, b, G, h):
    """Turn views [(fn, op, target[, name]), ...] plus raw A/b, G/h into equality and inequality rows."""
    eq, ineq = [], []                                           # each item: (row over scenarios, target, name, sign)
    for k, v in enumerate(views or []):
        fn, op, tgt = v[0], v[1], float(v[2])
        name = v[3] if len(v) > 3 else f"view {k}"
        row = [float(fn(r)) for r in scenarios]
        if op == "==":
            eq.append((row, tgt, name, 1.0))
        elif op == "<=":
            ineq.append((row, tgt, name, 1.0))
        elif op == ">=":
            ineq.append(([-x for x in row], -tgt, name, -1.0))  # E[f] >= t  <=>  E[-f] <= -t
        else:
            raise ValueError(f"view op must be '==', '<=' or '>=', got {op!r}")
    for rows, tg, out, tag in ((A, b, eq, "A"), (G, h, ineq, "G")):
        if rows:
            if len(rows) != len(tg or []) or any(len(r) != len(scenarios) for r in rows):
                raise ValueError(f"{tag} must be k x S with a matching target vector")
            out.extend(([float(x) for x in r], float(t), f"{tag} row {i}", 1.0) for i, (r, t) in enumerate(zip(rows, tg)))
    for row, tgt, name, _ in eq:                                # cheap infeasibility screens, one view at a time
        if not min(row) - 1e-12 <= tgt <= max(row) + 1e-12:
            raise ValueError(f"infeasible view {name}: target {tgt} outside scenario range [{min(row)}, {max(row)}]")
    for row, tgt, name, _ in ineq:
        if tgt < min(row) - 1e-12:
            raise ValueError(f"infeasible view {name}: no reweighting can push the expectation to {tgt}")
    return eq, ineq


def entropy_pool(scenarios, prior_probs=None, views=None, A=None, b=None, G=None, h=None, tol=1e-12, max_iter=200):
    """Posterior scenario probabilities closest to the prior (min KL) that satisfy the views.

    scenarios: S rows of asset returns. views: [(fn, op, target[, name])] with fn(row) -> float and op in
    '==', '<=', '>='; e.g. (lambda r: r[0], '==', 0.02), (lambda r: r[0] - r[1], '>=', 0.0),
    (lambda r: 1.0 if r[0] < -0.05 else 0.0, '==', 0.1). Raw rows A q = b and G q <= h are also accepted.
    Returns dict: q, mean, cov, kl, ens (exp entropy of q), views [{name, op, target, achieved}], iters.
    Raises ValueError on infeasible views (up-front range screen, or a dual that diverges / fails to converge).
    """
    S = len(scenarios)
    if S == 0:
        raise ValueError("need at least one scenario")
    n = len(scenarios[0])
    if any(len(r) != n for r in scenarios):
        raise ValueError("scenario rows must all have the same length")
    p = [1.0 / S] * S if prior_probs is None else [float(x) for x in prior_probs]
    if len(p) != S or any(x <= 0 for x in p) or abs(sum(p) - 1.0) > 1e-9:
        raise ValueError("prior_probs must be S positive numbers summing to 1")
    eq, ineq = _ep_rows(scenarios, views, A, b, G, h)
    rows = eq + ineq
    K, ne = len(rows), len(eq)
    if K == 0:
        q, it = list(p), 0                                      # no views: the posterior is the prior, exactly
    else:
        M = [r[0] for r in rows]
        c = [r[1] for r in rows]
        lp = [math.log(x) for x in p]

        def probs(th):
            z = [lp[s] - sum(th[k] * M[k][s] for k in range(K)) for s in range(S)]
            zm = max(z)
            e = [math.exp(v - zm) for v in z]
            tot = sum(e)
            return [v / tot for v in e], zm + math.log(tot)

        def obj(th):
            q_, lz = probs(th)
            return lz + sum(t * cc for t, cc in zip(th, c)), q_

        th = [0.0] * K
        f, q = obj(th)
        for it in range(1, max_iter + 1):
            Mq = [sum(M[k][s] * q[s] for s in range(S)) for k in range(K)]
            g = [c[k] - Mq[k] for k in range(K)]
            pg = [g[k] if (k < ne or th[k] > 0) else min(g[k], 0.0) for k in range(K)]
            if max(abs(x) for x in pg) < tol:
                break
            free = [k for k in range(K) if k < ne or th[k] > 0 or g[k] < 0]
            H = [[sum(q[s] * M[i][s] * M[j][s] for s in range(S)) - Mq[i] * Mq[j] for j in free] for i in free]
            ridge = 1e-12 * (max(H[i][i] for i in range(len(free))) or 1.0)
            for i in range(len(free)):
                H[i][i] += ridge
            try:
                d = _solve(H, [-g[k] for k in free])
            except ValueError:
                d = [-g[k] for k in free]                       # singular Hessian: fall back to a gradient step
            step = 1.0
            while step > 1e-12:
                trial = list(th)
                for k, dk in zip(free, d):
                    trial[k] = th[k] + step * dk
                    if k >= ne:
                        trial[k] = max(trial[k], 0.0)           # box-project the inequality multipliers
                ft, qt = obj(trial)
                if ft <= f + 1e-4 * sum(g[k] * (trial[k] - th[k]) for k in free) + 1e-15 * abs(f):
                    break                                       # Armijo (with a round-off allowance near the optimum)
                step *= 0.5
            else:
                break                                           # no descent possible: let the convergence check decide
            th, f, q = trial, ft, qt
            if max(abs(x) for x in th) > 1e8 or not math.isfinite(f):
                raise ValueError("infeasible views: the entropy-pooling dual diverged")
        res_eq = max([abs(sum(M[k][s] * q[s] for s in range(S)) - c[k]) for k in range(ne)] or [0.0])
        res_in = max([sum(M[k][s] * q[s] for s in range(S)) - c[k] for k in range(ne, K)] or [0.0])
        if res_eq > 1e-8 or res_in > 1e-8:
            raise ValueError(f"infeasible views: dual did not converge (eq residual {res_eq:.2e}, "
                             f"ineq violation {res_in:.2e})")
    mean = [sum(q[s] * scenarios[s][i] for s in range(S)) for i in range(n)]
    cov = [[sum(q[s] * (scenarios[s][i] - mean[i]) * (scenarios[s][j] - mean[j]) for s in range(S))
            for j in range(n)] for i in range(n)]
    kl = sum(qs * math.log(qs / ps) for qs, ps in zip(q, p) if qs > 0)
    ens = math.exp(-sum(qs * math.log(qs) for qs in q if qs > 0))
    report = []
    for k, (row, tgt, name, sign) in enumerate(rows):
        ach = sum(r * qs for r, qs in zip(row, q))
        op = "==" if k < ne else ("<=" if sign > 0 else ">=")
        report.append({"name": name, "op": op, "target": sign * tgt, "achieved": sign * ach})
    return {"q": q, "mean": mean, "cov": cov, "kl": kl, "ens": ens, "views": report, "iters": it}


def _selftest() -> bool:
    ok = {}
    vols = [0.15, 0.20, 0.25, 0.10]
    corr = [[1, .5, .4, .2], [.5, 1, .6, .1], [.4, .6, 1, .1], [.2, .1, .1, 1]]
    S = [[corr[i][j] * vols[i] * vols[j] for j in range(4)] for i in range(4)]
    w_mkt = [0.35, 0.25, 0.15, 0.25]
    pi = implied_returns(S, w_mkt)
    ok["no views: weights reproduce the market portfolio"] = all(abs(a - b) < 1e-12 for a, b in zip(weights(S, posterior(S, pi)), w_mkt))
    P, Q = [[1, -1, 0, 0]], [0.03]                                       # asset 0 beats asset 1 by 3%
    sure = posterior(S, pi, P, Q, confidence=[1e8])
    ok["near-certain view: posterior satisfies the view (P mu = Q)"] = abs((sure[0] - sure[1]) - 0.03) < 1e-5
    vague = posterior(S, pi, P, Q, confidence=[1e-8])
    ok["near-zero confidence: posterior stays at the prior"] = all(abs(a - b) < 1e-6 for a, b in zip(vague, pi))
    mid = posterior(S, pi, P, Q, confidence=[1.0])
    spread_prior, spread_mid = pi[0] - pi[1], mid[0] - mid[1]
    ok["normal confidence: posterior spread lies between prior and view"] = spread_prior < spread_mid < 0.03
    w = weights(S, mid)
    ok["the view tilts weight from asset 1 to asset 0"] = (w[0] - w[1]) > (w_mkt[0] - w_mkt[1])
    ok["implied returns rank with risk contribution"] = pi[2] > pi[3]
    try:
        posterior(S, pi, [[1, -1, 0]], [0.03])
        ok["planted bad input (view row has wrong length) is rejected"] = False
    except ValueError:
        ok["planted bad input (view row has wrong length) is rejected"] = True
    import random                                                        # entropy pooling checks (added 2026-10-16)
    rng = random.Random(20261016)
    scen = [[rng.gauss(0.01, 0.05), rng.gauss(0.005, 0.03), rng.gauss(0.0, 0.08)] for _ in range(250)]
    m0 = sum(r[0] for r in scen) / len(scen)
    ep = entropy_pool(scen, views=[(lambda r: r[0], "==", m0 + 0.01, "E[r_A] = prior + 1%")])
    ep0 = entropy_pool(scen)
    ok["entropy pooling: mean view hit to 1e-8, KL > 0, no views gives q == p exactly"] = (
        abs(ep["views"][0]["achieved"] - (m0 + 0.01)) < 1e-8 and ep["kl"] > 0 and ep0["q"] == [1.0 / len(scen)] * len(scen))
    try:
        entropy_pool(scen, views=[(lambda r: r[0], "==", max(r[0] for r in scen) + 0.01)])
        ok["entropy pooling: planted infeasible view (E[r] above max scenario) is rejected"] = False
    except ValueError:
        ok["entropy pooling: planted infeasible view (E[r] above max scenario) is rejected"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  implied returns {[round(x, 4) for x in pi]}; view 'A beats B by 3%': spread prior {spread_prior:.4f} -> "
          f"posterior {spread_mid:.4f}; weights {[round(x, 3) for x in w]} vs market {w_mkt}")
    print(f"  entropy pooling (S={len(scen)}): E[r_A] {m0:.4f} -> {ep['mean'][0]:.4f}; KL {ep['kl']:.4f}; "
          f"effective scenarios {ep['ens']:.1f} of {len(scen)}; Newton iters {ep['iters']}")
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
