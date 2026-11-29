"""hawkes - univariate Hawkes self-exciting point process, exponential kernel (backs the hawkes skill).

Intensity:  lambda(t) = mu + sum_{t_i < t} alpha * exp(-beta * (t - t_i)),   0 <= alpha < beta
Each event spawns on average alpha/beta children (the BRANCHING RATIO n). n = 0 is a plain Poisson process;
n -> 1 is critical (almost every event is a reaction to an earlier one); n >= 1 explodes and is rejected.
Stationary event rate = mu / (1 - n).

    from hawkes import simulate, loglik, fit, rescaled_gaps, ks_exp1
    ts = simulate(mu=0.5, alpha=0.8, beta=1.2, T=4000, seed=1)        # Ogata thinning, seeded
    loglik(ts, T=4000, mu=0.5, alpha=0.8, beta=1.2)
    f = fit(ts, T=4000)       # MLE by a built-in Nelder-Mead; f["mu"], f["alpha"], f["beta"], f["n"]
    ks_exp1(rescaled_gaps(ts, f["mu"], f["alpha"], f["beta"]))         # time-rescaling goodness of fit
    python hawkes.py --selftest
    python hawkes.py --times times.txt [--T 1000]     # one timestamp per line, sorted

Time-rescaling: if the model is right, the compensator increments Lambda(t_i) - Lambda(t_{i-1}) are iid
Exp(1). ks_exp1 returns the Kolmogorov-Smirnov statistic D and an asymptotic p-value; small p = model wrong.
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True                      # importing a sibling must not leave __pycache__ in its folder
SK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SK / "nelder-mead"))

from nelder_mead import nelder_mead as _nm          # noqa: E402


def _check_params(mu, alpha, beta):
    if not (mu > 0):
        raise ValueError("mu must be > 0")
    if alpha < 0 or not (beta > 0):
        raise ValueError("need alpha >= 0 and beta > 0")
    if alpha >= beta:
        raise ValueError(f"explosive: branching ratio alpha/beta = {alpha / beta:.3f} >= 1")


def _check_times(ts, T):
    for k in range(1, len(ts)):
        if ts[k] < ts[k - 1]:
            raise ValueError(f"timestamps must be sorted ascending (t[{k}]={ts[k]} < t[{k - 1}]={ts[k - 1]})")
    if ts and (ts[0] < 0 or ts[-1] > T):
        raise ValueError("timestamps must lie in [0, T]")


def simulate(mu, alpha, beta, T, seed=0, max_events=2_000_000):
    """Ogata thinning. Between events the intensity only decays, so the intensity just after the current
    time is a valid upper bound for the next candidate."""
    _check_params(mu, alpha, beta)
    rng = random.Random(seed)
    t, S, out = 0.0, 0.0, []           # S = sum exp(-beta (t - t_i)) at the current time
    while True:
        lam_bar = mu + alpha * S
        w = rng.expovariate(lam_bar)
        t_new = t + w
        if t_new > T:
            return out
        S *= math.exp(-beta * w)
        t = t_new
        if rng.random() * lam_bar <= mu + alpha * S:
            out.append(t)
            S += 1.0
            if len(out) > max_events:
                raise RuntimeError("max_events exceeded")


def loglik(ts, T, mu, alpha, beta):
    """Exact log-likelihood on [0, T]: sum log lambda(t_i) - integral_0^T lambda."""
    _check_params(mu, alpha, beta)
    _check_times(ts, T)
    ll, A, prev = 0.0, 0.0, None
    for t in ts:
        if prev is not None:
            A = math.exp(-beta * (t - prev)) * (1.0 + A)
        lam = mu + alpha * A
        if lam <= 0:
            return -math.inf
        ll += math.log(lam)
        prev = t
    comp = mu * T + (alpha / beta) * sum(1.0 - math.exp(-beta * (T - t)) for t in ts)
    return ll - comp


def nelder_mead(f, x0, step=0.5, max_iter=800, tol=1e-9):
    """Minimise f over R^d. Plain Nelder-Mead (reflect / expand / contract / shrink) from the shared
    nelder-mead skill; hawkes settings: f-spread stop only, inside contraction only."""
    return _nm(f, x0, step=step, tol=tol, max_iter=max_iter, x_tol=None, outside_contraction=False)


def _unpack(z):
    """Unconstrained z -> (mu, alpha, beta) with mu > 0, beta > 0, 0 < alpha < beta."""
    mu = math.exp(max(-50.0, min(50.0, z[0])))
    beta = math.exp(max(-30.0, min(30.0, z[2])))
    n = 1.0 / (1.0 + math.exp(-max(-50.0, min(50.0, z[1]))))
    return mu, n * beta, beta


def fit(ts, T, starts=((0.5, 1.0), (0.2, 0.1), (0.7, 5.0))):
    """MLE of (mu, alpha, beta) with alpha < beta enforced by the parameterisation. `starts` are
    (branching ratio, beta-in-units-of-event-rate) restarts; the best log-likelihood wins."""
    _check_times(ts, T)
    if len(ts) < 10:
        raise ValueError("need at least 10 events to fit")
    rate = len(ts) / T
    neg = lambda z: -loglik(ts, T, *_unpack(z))
    best = None
    for n0, b0 in starts:
        z0 = [math.log(rate * (1 - n0)), math.log(n0 / (1 - n0)), math.log(b0 * rate)]
        z, v = nelder_mead(neg, z0)
        z, v = nelder_mead(neg, z, step=0.1)          # restart from the optimum to polish
        if best is None or v < best[1]:
            best = (z, v)
    mu, alpha, beta = _unpack(best[0])
    return {"mu": mu, "alpha": alpha, "beta": beta, "n": alpha / beta, "loglik": -best[1],
            "events": len(ts), "rate": rate, "stationary_rate": mu / (1 - alpha / beta)}


def rescaled_gaps(ts, mu, alpha, beta, T=None):
    """Compensator increments Lambda(t_i) - Lambda(t_{i-1}) (first one from time 0). Exp(1) iid if the model
    is right."""
    if alpha >= beta:
        _check_params(mu, alpha, beta)
    _check_times(ts, T if T is not None else (ts[-1] if ts else 0.0))
    out, S, prev = [], 0.0, 0.0           # S = sum exp(-beta (prev - t_j)) over events up to and incl. prev
    for t in ts:
        dt = t - prev
        out.append(mu * dt + (alpha / beta) * S * (1.0 - math.exp(-beta * dt)) if beta > 0 else mu * dt)
        S = S * math.exp(-beta * dt) + 1.0
        prev = t
    return out


def ks_exp1(xs):
    """One-sample KS test against Exp(1). Returns (D, p) with the Kolmogorov asymptotic p-value."""
    n = len(xs)
    if n == 0:
        raise ValueError("no data")
    s = sorted(xs)
    D = 0.0
    for i, x in enumerate(s):
        F = 1.0 - math.exp(-x)
        D = max(D, (i + 1) / n - F, F - i / n)
    lam = (math.sqrt(n) + 0.12 + 0.11 / math.sqrt(n)) * D
    p = 0.0
    for k in range(1, 101):
        term = 2.0 * (-1) ** (k - 1) * math.exp(-2.0 * k * k * lam * lam)
        p += term
        if abs(term) < 1e-12:
            break
    return D, max(0.0, min(1.0, p))


# ---------------------------------------------------------------- selftest

def _selftest() -> bool:
    ok, note = {}, {}
    mu, alpha, beta, T = 0.5, 0.8, 1.2, 4000.0
    ts = simulate(mu, alpha, beta, T, seed=1)
    expected = mu * T / (1 - alpha / beta)
    ok["simulation event count matches mu*T/(1-n)"] = abs(len(ts) - expected) < 0.15 * expected
    note["simulation event count matches mu*T/(1-n)"] = f"{len(ts)} events vs expected {expected:.0f}"

    f = fit(ts, T)
    ok["fit recovers known params (branching ratio within 0.1)"] = (
        abs(f["n"] - alpha / beta) < 0.1 and abs(f["mu"] - mu) < 0.25 * mu and abs(f["beta"] - beta) < 0.5 * beta)
    note["fit recovers known params (branching ratio within 0.1)"] = (
        f"mu {f['mu']:.3f}/{mu}, alpha {f['alpha']:.3f}/{alpha}, beta {f['beta']:.3f}/{beta}, "
        f"n {f['n']:.3f}/{alpha / beta:.3f}")

    ll_true = loglik(ts, T, mu, alpha, beta)
    ok["MLE log-likelihood >= log-likelihood at the true params"] = f["loglik"] >= ll_true - 1e-6
    note["MLE log-likelihood >= log-likelihood at the true params"] = f"{f['loglik']:.2f} vs {ll_true:.2f}"

    pois = simulate(1.0, 0.0, 1.0, 3000.0, seed=2)
    fp = fit(pois, 3000.0)
    ok["homogeneous Poisson fits branching ratio near 0"] = fp["n"] < 0.1
    note["homogeneous Poisson fits branching ratio near 0"] = f"n {fp['n']:.4f}, mu {fp['mu']:.3f} (true 1.0), {len(pois)} events"

    D, p = ks_exp1(rescaled_gaps(ts, f["mu"], f["alpha"], f["beta"], T))
    Dw, pw = ks_exp1(rescaled_gaps(ts, len(ts) / T, 0.0, 1.0, T))
    ok["time-rescaled residuals pass KS for the right model, fail for Poisson"] = p > 0.05 and pw < 0.01
    note["time-rescaled residuals pass KS for the right model, fail for Poisson"] = (
        f"Hawkes fit D={D:.4f} p={p:.3f}; Poisson-on-Hawkes D={Dw:.4f} p={pw:.2e}")

    rejected = 0
    for bad in (lambda: simulate(0.5, 1.2, 1.2, 100, seed=0), lambda: loglik([1.0, 2.0], 5.0, 0.5, 2.0, 1.0)):
        try:
            bad()
        except ValueError:
            rejected += 1
    ok["planted explosive params (alpha >= beta) rejected"] = rejected == 2
    note["planted explosive params (alpha >= beta) rejected"] = f"{rejected}/2 raised ValueError"

    rejected = 0
    for bad in (lambda: loglik([1.0, 3.0, 2.0], 5.0, 0.5, 0.5, 1.0), lambda: fit([float(k) for k in range(20, 0, -1)], 30.0)):
        try:
            bad()
        except ValueError:
            rejected += 1
    ok["planted unsorted timestamps rejected"] = rejected == 2
    note["planted unsorted timestamps rejected"] = f"{rejected}/2 raised ValueError"

    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k + "  (" + note[k] + ")")
    print(f"  {sum(ok.values())}/{len(ok)} checks passed")
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    path, T = None, None
    i = 0
    while i < len(argv):
        if argv[i] == "--times" and i + 1 < len(argv):
            path = argv[i + 1]
            i += 2
        elif argv[i] == "--T" and i + 1 < len(argv):
            T = float(argv[i + 1])
            i += 2
        else:
            print(__doc__)
            return 2
    if path is None:
        print(__doc__)
        return 2
    with open(path) as fh:
        ts = [float(line) for line in fh if line.strip()]
    if T is None:
        T = ts[-1] if ts else 0.0
    f = fit(ts, T)
    D, p = ks_exp1(rescaled_gaps(ts, f["mu"], f["alpha"], f["beta"], T))
    print(f"events {f['events']}  mu {f['mu']:.6g}  alpha {f['alpha']:.6g}  beta {f['beta']:.6g}  "
          f"branching n {f['n']:.4f}  loglik {f['loglik']:.3f}")
    print(f"time-rescaling KS vs Exp(1): D={D:.4f} p={p:.4f}" + ("  (model rejected at 5%)" if p < 0.05 else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
