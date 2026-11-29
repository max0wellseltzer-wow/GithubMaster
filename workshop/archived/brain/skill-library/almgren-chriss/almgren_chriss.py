"""almgren_chriss - optimal execution schedule (Almgren & Chriss 2000, discrete-time) for liquidating X shares
over N periods (backs the almgren-chriss skill).

Model (period length tau, horizon T = N*tau, trade n_k = x_{k-1} - x_k in period k, rate v_k = n_k / tau):
    permanent impact   g(v) = gamma * v                 (shifts the price for everyone after you)
    temporary impact   h(v) = eps * sign(v) + eta * v   (paid on your own trade only)
    E[cost] = 0.5*gamma*X^2 + eps*sum|n_k| + (eta_tilde/tau)*sum n_k^2,   eta_tilde = eta - 0.5*gamma*tau
    Var[cost] = sigma^2 * tau * sum_{k=1..N} x_k^2         (sigma = price vol per unit time, in $/share)
Minimising E + lambda*Var gives the closed form
    x_j = X * sinh(kappa*(T - t_j)) / sinh(kappa*T),
    cosh(kappa*tau) = 1 + lambda*sigma^2*tau^2 / (2*eta_tilde)          (the discrete kappa)
lambda -> 0 is the straight-line TWAP; larger lambda sells faster up front to cut risk.

    from almgren_chriss import schedule, cost_of, twap, frontier
    s = schedule(X=1e6, N=10, sigma=0.95, eta=2.5e-6, gamma=2.5e-7, lam=1e-6)
    s["holdings"], s["trades"], s["E"], s["V"], s["U"]
    frontier(X=1e6, N=10, sigma=0.95, eta=2.5e-6, gamma=2.5e-7, lams=[1e-8, 1e-7, 1e-6, 1e-5])
    python almgren_chriss.py --selftest
    python almgren_chriss.py --X 1e6 --N 10 --sigma 0.95 --eta 2.5e-6 --gamma 2.5e-7 --lam 1e-6

Units must agree: X in shares, sigma in $/share per sqrt(time unit), eta in $/share per (share/time unit),
gamma in $/share per share, tau in the same time unit (default 1 = one period).
"""
from __future__ import annotations

import math
import random
import sys


def _check(X, N, sigma, eta, gamma, lam, tau, eps):
    if not isinstance(N, int) or N < 1:
        raise ValueError("N must be an integer >= 1")
    if X < 0:
        raise ValueError("X must be >= 0 (for a buy program, flip the sign of the result)")
    if eta < 0 or gamma < 0 or sigma < 0 or lam < 0 or eps < 0:
        raise ValueError("eta, gamma, sigma, lambda and eps must be non-negative")
    if tau <= 0:
        raise ValueError("tau must be > 0")
    eta_t = eta - 0.5 * gamma * tau
    if eta_t <= 0:
        raise ValueError(f"eta_tilde = eta - gamma*tau/2 = {eta_t:g} must be > 0 (temporary impact too small "
                         "relative to permanent impact; the model has no interior optimum)")
    return eta_t


def cost_of(holdings, X, sigma, eta, gamma, tau=1.0, eps=0.0, lam=0.0):
    """E, V and U = E + lam*V for any holdings path x_0=X, ..., x_N=0."""
    N = len(holdings) - 1
    eta_t = _check(X, max(N, 1), sigma, eta, gamma, lam, tau, eps)
    if abs(holdings[0] - X) > 1e-9 * max(1.0, X) or abs(holdings[-1]) > 1e-9 * max(1.0, X):
        raise ValueError("holdings must start at X and end at 0")
    trades = [holdings[k - 1] - holdings[k] for k in range(1, N + 1)]
    E = 0.5 * gamma * X * X + eps * sum(abs(n) for n in trades) + (eta_t / tau) * sum(n * n for n in trades)
    V = sigma * sigma * tau * sum(x * x for x in holdings[1:])
    return {"E": E, "V": V, "U": E + lam * V}


def kappa_of(sigma, eta, gamma, lam, tau=1.0):
    eta_t = eta - 0.5 * gamma * tau
    arg = 1.0 + lam * sigma * sigma * tau * tau / (2.0 * eta_t)
    return math.acosh(arg) / tau


def schedule(X, N, sigma, eta, gamma, lam, tau=1.0, eps=0.0):
    """Optimal holdings x_0..x_N, trades n_1..n_N, and E / V / U of that schedule."""
    _check(X, N, sigma, eta, gamma, lam, tau, eps)
    T = N * tau
    kappa = kappa_of(sigma, eta, gamma, lam, tau)
    if kappa * T < 1e-8:                                   # lambda -> 0 limit: straight line
        hold = [X * (1 - j / N) for j in range(N + 1)]
    elif kappa * T > 700:                                  # avoid sinh overflow: use the exp ratio
        hold = [X * math.exp(-kappa * j * tau) * (1 - math.exp(-2 * kappa * (T - j * tau))) /
                (1 - math.exp(-2 * kappa * T)) for j in range(N + 1)]
    else:
        s = math.sinh(kappa * T)
        hold = [X * math.sinh(kappa * (T - j * tau)) / s for j in range(N + 1)]
    hold[0], hold[-1] = float(X), 0.0
    trades = [hold[k - 1] - hold[k] for k in range(1, N + 1)]
    c = cost_of(hold, X, sigma, eta, gamma, tau, eps, lam)
    half = None
    if X > 0:
        for j, x in enumerate(hold):
            if x <= X / 2:
                half = j * tau
                break
    return {"holdings": hold, "trades": trades, "kappa": kappa, "E": c["E"], "V": c["V"], "U": c["U"],
            "lam": lam, "half_sold_by": half}


def twap(X, N):
    return [X * (1 - j / N) for j in range(N + 1)]


def frontier(X, N, sigma, eta, gamma, lams, tau=1.0, eps=0.0):
    """Efficient frontier: (lambda, E, V, sd) for each lambda, sorted by lambda."""
    out = []
    for lam in sorted(lams):
        s = schedule(X, N, sigma, eta, gamma, lam, tau, eps)
        out.append({"lam": lam, "E": s["E"], "V": s["V"], "sd": math.sqrt(s["V"])})
    return out


# ---------------------------------------------------------------- selftest

def _selftest() -> bool:
    # Illustrative numbers in the spirit of the paper's example (1M shares, ~$0.95/share vol per period).
    X, N, sigma, eta, gamma = 1_000_000, 10, 0.95, 2.5e-6, 2.5e-7
    ok, note = {}, {}

    s0 = schedule(X, N, sigma, eta, gamma, lam=1e-14)
    tw = twap(X, N)
    dev = max(abs(a - b) for a, b in zip(s0["holdings"], tw)) / X
    ok["lambda -> 0 gives the linear TWAP schedule"] = dev < 1e-4
    note["lambda -> 0 gives the linear TWAP schedule"] = f"max |x - TWAP| = {dev:.2e} of X"

    lo = schedule(X, N, sigma, eta, gamma, lam=1e-7)
    hi = schedule(X, N, sigma, eta, gamma, lam=1e-5)
    ok["larger lambda front-loads"] = (hi["trades"][0] > lo["trades"][0] > X / N * 0.999
                                       and all(h <= l + 1e-6 for h, l in zip(hi["holdings"], lo["holdings"])))
    note["larger lambda front-loads"] = (f"first trade {lo['trades'][0]:,.0f} (lam 1e-7) vs {hi['trades'][0]:,.0f} "
                                         f"(lam 1e-5), TWAP {X / N:,.0f}")

    sums = [abs(sum(schedule(X, N, sigma, eta, gamma, lam)["trades"]) - X) for lam in (0, 1e-7, 1e-5, 1e-3)]
    ok["trades sum to X"] = max(sums) < 1e-6 * X
    note["trades sum to X"] = f"worst |sum - X| = {max(sums):.2e}"

    lam = 1e-6
    opt = schedule(X, N, sigma, eta, gamma, lam)
    ct = cost_of(tw, X, sigma, eta, gamma, lam=lam)
    rng = random.Random(5)
    worse = 0
    for _ in range(200):
        p = [opt["holdings"][0]] + [x + rng.gauss(0, 0.01 * X) for x in opt["holdings"][1:-1]] + [0.0]
        if cost_of(p, X, sigma, eta, gamma, lam=lam)["U"] >= opt["U"] - 1e-9 * abs(opt["U"]):
            worse += 1
    ok["optimal E+lambda*V <= TWAP's (and beats 200 random perturbations)"] = opt["U"] <= ct["U"] and worse == 200
    note["optimal E+lambda*V <= TWAP's (and beats 200 random perturbations)"] = (
        f"U_opt {opt['U']:,.0f} vs U_twap {ct['U']:,.0f}; {worse}/200 perturbations worse")

    fr = frontier(X, N, sigma, eta, gamma, [0, 1e-8, 1e-7, 1e-6, 1e-5, 1e-4])
    mono = all(fr[k + 1]["V"] < fr[k]["V"] and fr[k + 1]["E"] > fr[k]["E"] for k in range(len(fr) - 1))
    ok["frontier monotone (more variance accepted -> lower expected cost)"] = mono
    note["frontier monotone (more variance accepted -> lower expected cost)"] = " | ".join(
        f"lam {r['lam']:g}: E {r['E']:,.0f} sd {r['sd']:,.0f}" for r in fr[::2])

    one = schedule(X, 1, sigma, eta, gamma, lam=1e-5)
    ok["N=1 sells everything in one period"] = one["trades"] == [float(X)]
    note["N=1 sells everything in one period"] = f"trades {one['trades']}"

    rejected = 0
    for bad in (lambda: schedule(X, 0, sigma, eta, gamma, 1e-6), lambda: schedule(X, N, sigma, -1e-6, gamma, 1e-6),
                lambda: schedule(X, N, sigma, 1e-7, 1e-6, 1e-6), lambda: schedule(X, N, sigma, eta, gamma, -1.0)):
        try:
            bad()
        except ValueError:
            rejected += 1
    ok["planted bad input (N<1, negative eta, eta_tilde<=0, negative lambda) rejected"] = rejected == 4
    note["planted bad input (N<1, negative eta, eta_tilde<=0, negative lambda) rejected"] = f"{rejected}/4 raised ValueError"

    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k + "  (" + note[k] + ")")
    print(f"  {sum(ok.values())}/{len(ok)} checks passed")
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    keys = {"--X": None, "--N": None, "--sigma": None, "--eta": None, "--gamma": "0", "--lam": None,
            "--tau": "1", "--eps": "0"}
    i = 0
    while i < len(argv):
        if argv[i] in keys and i + 1 < len(argv):
            keys[argv[i]] = argv[i + 1]
            i += 2
        else:
            print(__doc__)
            return 2
    if any(v is None for v in keys.values()):
        print(__doc__)
        return 2
    s = schedule(float(keys["--X"]), int(keys["--N"]), float(keys["--sigma"]), float(keys["--eta"]),
                 float(keys["--gamma"]), float(keys["--lam"]), float(keys["--tau"]), float(keys["--eps"]))
    print(f"kappa={s['kappa']:.6g}  E={s['E']:,.2f}  sd={math.sqrt(s['V']):,.2f}  U={s['U']:,.2f}  "
          f"half sold by t={s['half_sold_by']}")
    for k, (x, n) in enumerate(zip(s["holdings"][1:], s["trades"]), 1):
        print(f"  period {k:>3}: sell {n:>14,.1f}   hold {x:>14,.1f}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
