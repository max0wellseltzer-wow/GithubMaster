"""sprt - decide "is the edge real?" while results arrive one at a time, without peeking bias (backs the sprt-sequential skill).

Checking a forward record after every trade with an ordinary significance test and stopping when it says p < 0.05
inflates false positives badly (optional stopping). Wald's Sequential Probability Ratio Test is built for peeking:
after each observation it updates the log-likelihood ratio of H1 vs H0 and stops at fixed boundaries
    upper = log((1 - beta) / alpha)   -> accept H1 (edge)
    lower = log(beta / (1 - alpha))   -> accept H0 (no edge)
keeping error rates near alpha and beta, usually with far fewer observations than a fixed-sample test.

    from sprt import BernoulliSPRT, GaussianSPRT, fixed_n_bernoulli
    t = BernoulliSPRT(p0=0.50, p1=0.55, alpha=0.05, beta=0.20, max_n=5000)
    for win in outcomes:
        if t.update(win) != "continue": break
    t.decision, t.n, t.llr
    python sprt.py --selftest
"""
from __future__ import annotations

import math
import random
import sys
from statistics import NormalDist


class _SPRT:
    def __init__(self, alpha, beta, max_n):
        if not (0 < alpha < 1 and 0 < beta < 1):
            raise ValueError("alpha and beta must be in (0, 1)")
        if max_n is not None and max_n < 1:
            raise ValueError("max_n must be >= 1")
        self.upper = math.log((1 - beta) / alpha)
        self.lower = math.log(beta / (1 - alpha))
        self.max_n, self.llr, self.n, self.decision = max_n, 0.0, 0, "continue"

    def _step(self, inc):
        if self.decision != "continue":
            return self.decision
        self.n += 1
        self.llr += inc
        if self.llr >= self.upper:
            self.decision = "accept_h1"
        elif self.llr <= self.lower:
            self.decision = "accept_h0"
        elif self.max_n is not None and self.n >= self.max_n:
            self.decision = "inconclusive"          # truncated: report it as such, never as a pass
        return self.decision


class BernoulliSPRT(_SPRT):
    """H0: win prob = p0 vs H1: win prob = p1 (p1 > p0)."""

    def __init__(self, p0, p1, alpha=0.05, beta=0.2, max_n=None):
        if not (0 < p0 < p1 < 1):
            raise ValueError("need 0 < p0 < p1 < 1")
        super().__init__(alpha, beta, max_n)
        self.w, self.l = math.log(p1 / p0), math.log((1 - p1) / (1 - p0))

    def update(self, success):
        return self._step(self.w if success else self.l)


class GaussianSPRT(_SPRT):
    """H0: mean = mu0 vs H1: mean = mu1, known sigma (e.g. per-trade return sd from history)."""

    def __init__(self, mu0, mu1, sigma, alpha=0.05, beta=0.2, max_n=None):
        if sigma <= 0 or mu1 == mu0:
            raise ValueError("need sigma > 0 and mu1 != mu0")
        super().__init__(alpha, beta, max_n)
        self.mu0, self.mu1, self.s2 = mu0, mu1, sigma * sigma

    def update(self, x):
        return self._step(((x - self.mu0) ** 2 - (x - self.mu1) ** 2) / (2 * self.s2))


def fixed_n_bernoulli(p0, p1, alpha=0.05, beta=0.2):
    """Sample size of the equivalent one-sided fixed-sample test, for comparison."""
    nd = NormalDist()
    za, zb = nd.inv_cdf(1 - alpha), nd.inv_cdf(1 - beta)
    return math.ceil(((za * math.sqrt(p0 * (1 - p0)) + zb * math.sqrt(p1 * (1 - p1))) / (p1 - p0)) ** 2)


def _run(rng, p, p0, p1, max_n=20000):
    t = BernoulliSPRT(p0, p1, 0.05, 0.2, max_n)
    while t.update(rng.random() < p) == "continue":
        pass
    return t


def _selftest() -> bool:
    ok = {}
    rng = random.Random(42)
    runs = 600
    h0 = [_run(rng, 0.50, 0.50, 0.55) for _ in range(runs)]
    h1 = [_run(rng, 0.55, 0.50, 0.55) for _ in range(runs)]
    fp = sum(t.decision == "accept_h1" for t in h0) / runs
    power = sum(t.decision == "accept_h1" for t in h1) / runs
    asn = sum(t.n for t in h0 + h1) / (2 * runs)
    fixed = fixed_n_bernoulli(0.5, 0.55)
    ok["no edge: false 'edge' calls at or under alpha (<= 6%)"] = fp <= 0.06
    ok["real edge: power near 1 - beta (>= 75%)"] = power >= 0.75
    ok["average sample size well below the fixed-sample test"] = asn < 0.8 * fixed

    naive_fp = 0
    nd = NormalDist()
    for _ in range(300):                                  # peek after every trade with a z-test, stop at p < .05
        wins = 0
        for n in range(1, 1001):
            wins += rng.random() < 0.5
            if n >= 20 and (wins - 0.5 * n) / math.sqrt(0.25 * n) > nd.inv_cdf(0.95):
                naive_fp += 1
                break
    ok["contrast: naive peeking at a z-test inflates false positives (> 20%)"] = naive_fp / 300 > 0.20

    g = GaussianSPRT(0.0, 0.1, 1.0)
    lr = 0.0
    for x in (0.3, -0.2, 0.5):
        lr += ((x - 0.0) ** 2 - (x - 0.1) ** 2) / 2
        g.update(x)
    ok["Gaussian LLR matches the closed form"] = abs(g.llr - lr) < 1e-15 and g.decision == "continue"
    t = BernoulliSPRT(0.5, 0.55, max_n=10)
    for _ in range(10):
        t.update(True if _ % 2 else False)
    ok["truncation reports 'inconclusive', never a pass"] = t.decision == "inconclusive"
    try:
        BernoulliSPRT(0.6, 0.55)
        ok["planted bad input (p1 <= p0) is rejected"] = False
    except ValueError:
        ok["planted bad input (p1 <= p0) is rejected"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  win rate 50% vs 55%, alpha 5%, beta 20%: false-edge {fp:.1%}, power {power:.1%}, mean n {asn:.0f} "
          f"vs fixed-sample n {fixed}; naive peek-every-trade z-test false-edge {naive_fp / 300:.0%}")
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
