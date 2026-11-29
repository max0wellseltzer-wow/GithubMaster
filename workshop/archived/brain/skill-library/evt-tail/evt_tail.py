"""evt_tail - how fat is the loss tail, and what are 99%/99.9% VaR and expected shortfall really? (backs the evt-tail skill)

A normal distribution badly understates extreme losses, and a plain historical quantile has almost no data past
99%. Extreme value theory models just the tail:
  * hill(losses, k): Hill estimator of the tail index xi from the k largest losses (xi = 1/alpha; 0 = thin tail,
    0.25 ~ Student-t(4), >= 0.5 infinite variance, >= 1 infinite mean).
  * pot(losses, threshold_q): peaks-over-threshold - fit a generalised Pareto distribution (probability-weighted
    moments, Hosking & Wallis 1987) to exceedances over a high threshold, then VaR and ES at any level q.

Losses are POSITIVE numbers (pass -returns).

    from evt_tail import hill, pot, normal_var
    hill(losses, k=100)                         # -> xi
    fit = pot(losses, threshold_q=0.95)         # -> {u, xi, sigma, n_exceed, var(q), es(q)}
    fit["var"](0.999), fit["es"](0.999)
    python evt_tail.py --selftest
"""
from __future__ import annotations

import math
import random
import sys
from statistics import NormalDist, fmean, pstdev


def hill(losses, k):
    x = sorted((v for v in losses if v > 0), reverse=True)
    if not (2 <= k < len(x)):
        raise ValueError("k must be between 2 and the number of positive losses - 1")
    ref = math.log(x[k])
    return sum(math.log(v) - ref for v in x[:k]) / k


def gpd_pwm(exceed):
    """Generalised Pareto (xi, sigma) by probability-weighted moments."""
    y = sorted(exceed)
    n = len(y)
    if n < 10:
        raise ValueError("need at least 10 exceedances to fit the tail")
    a0 = fmean(y)
    a1 = sum((n - i) / (n - 1) * v for i, v in enumerate(y, start=1)) / n
    den = a0 - 2 * a1
    return 2 - a0 / den, 2 * a0 * a1 / den


def pot(losses, threshold_q=0.95):
    if not (0.5 <= threshold_q < 1):
        raise ValueError("threshold_q must be in [0.5, 1)")
    xs = sorted(losses)
    n = len(xs)
    u = xs[int(threshold_q * n)]
    exc = [v - u for v in xs if v > u]
    xi, sigma = gpd_pwm(exc)
    ratio = len(exc) / n

    def var(q):
        if not (1 - ratio <= q < 1):
            raise ValueError(f"q must be in [{1 - ratio:.4f}, 1) - below that, use the empirical quantile")
        if abs(xi) < 1e-9:
            return u - sigma * math.log((1 - q) / ratio)
        return u + sigma / xi * (((1 - q) / ratio) ** (-xi) - 1)

    def es(q):
        if xi >= 1:
            return math.inf                       # tail too fat: expected shortfall does not exist
        return (var(q) + sigma - xi * u) / (1 - xi)

    return {"u": u, "xi": xi, "sigma": sigma, "n_exceed": len(exc), "var": var, "es": es}


def normal_var(losses, q):
    return fmean(losses) + pstdev(losses) * NormalDist().inv_cdf(q)


def _t(rng, df):
    return rng.gauss(0, 1) / math.sqrt(sum(rng.gauss(0, 1) ** 2 for _ in range(df)) / df)


def _selftest() -> bool:
    ok = {}
    rng = random.Random(17)
    pareto = [(1 - rng.random()) ** (-1 / 3) for _ in range(20000)]          # tail index alpha 3 -> xi 1/3
    h = hill(pareto, 500)
    ok["Hill recovers xi = 1/3 on Pareto(3) (+/- 0.05)"] = abs(h - 1 / 3) < 0.05
    ex = [rng.expovariate(1.0) for _ in range(5000)]
    xi0, s0 = gpd_pwm(ex)
    ok["GPD fit on exponential gives xi ~ 0, sigma ~ 1"] = abs(xi0) < 0.06 and abs(s0 - 1) < 0.08
    t4 = [_t(rng, 4) for _ in range(20000)]
    fit = pot(t4, 0.95)
    ok["Student-t(4) tail: xi near 0.25 (0.1-0.4)"] = 0.1 < fit["xi"] < 0.4
    true_q = 7.173                                                             # t(4) 99.9% quantile, standard tables
    evt, nv = fit["var"](0.999), normal_var(t4, 0.999)
    ok["99.9% VaR: EVT within 15% of truth, normal far below"] = abs(evt / true_q - 1) < 0.15 and nv < 0.75 * true_q
    ok["ES exceeds VaR at the same level"] = fit["es"](0.999) > evt
    gauss = [rng.gauss(0, 1) for _ in range(20000)]
    ok["normal data: tail fit thin (xi < 0.1)"] = pot(gauss, 0.95)["xi"] < 0.1
    try:
        hill(pareto[:50], 60)
        ok["planted bad input (k >= sample size) is rejected"] = False
    except ValueError:
        ok["planted bad input (k >= sample size) is rejected"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  Pareto(3) Hill xi {h:.3f} (true 0.333); t(4) POT xi {fit['xi']:.3f}; 99.9% VaR: EVT {evt:.2f}, "
          f"normal {nv:.2f}, true {true_q}; ES {fit['es'](0.999):.2f}")
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
