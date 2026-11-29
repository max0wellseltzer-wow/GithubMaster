"""kelly - growth-optimal bet / position size, and why to bet less than it (backs kelly-sizing).

The Kelly criterion picks the fraction of capital that maximizes long-run compound growth. For a bet that wins b
per 1 risked with probability p (loses the stake otherwise): f* = p - (1-p)/b. For a continuous return stream
with mean mu and variance sigma^2 (small-return approximation): f* = mu / sigma^2. It returns 0 when there is no
edge - never a negative or "short the bad bet" size. And it exposes the growth curve g(f), which shows the brutal
asymmetry: betting 2x Kelly drives growth to about ZERO, beyond that negative, while half-Kelly keeps ~75% of
the growth with far less variance - which is why fractional Kelly is the default when p and b are ESTIMATES.
Paper-only research tool. Pure stdlib.

    from kelly import kelly_binary, kelly_continuous, growth_rate, fractional
    kelly_binary(p=0.55, b=1.0)          # 0.10
    growth_rate(0.10, p=0.55, b=1.0)     # expected log-growth per bet
    python kelly.py --selftest
"""
from __future__ import annotations

import math
import sys


def kelly_binary(p: float, b: float) -> float:
    """Kelly fraction for a bet paying b-to-1 that wins with probability p. 0 if there's no edge."""
    if not 0 <= p <= 1 or b <= 0:
        raise ValueError("need 0 <= p <= 1 and b > 0")
    return max(0.0, p - (1 - p) / b)


def kelly_continuous(mu: float, sigma: float) -> float:
    """Kelly leverage for a return stream with per-period mean mu and stdev sigma. 0 if mu <= 0."""
    if sigma <= 0:
        raise ValueError("sigma must be > 0")
    return max(0.0, mu / (sigma * sigma))


def growth_rate(f: float, p: float, b: float) -> float:
    """Expected log-growth per bet when staking fraction f: p*ln(1+b*f) + (1-p)*ln(1-f)."""
    if f >= 1:
        return -math.inf
    return p * math.log(1 + b * f) + (1 - p) * math.log(1 - f)


def fractional(f_star: float, fraction: float = 0.5) -> float:
    """Fractional Kelly - the sane default when p/b are estimated, not known."""
    return f_star * fraction


def _selftest() -> bool:
    ok = {}
    f = kelly_binary(0.6, 1.0)
    ok["p=0.6 even-money bet -> Kelly 20%"] = (abs(f - 0.2) < 1e-12)
    ok["no edge (p=0.5, even money) -> bet nothing"] = (kelly_binary(0.5, 1.0) == 0.0)
    ok["a negative edge -> bet nothing (never a negative size)"] = (kelly_binary(0.4, 1.0) == 0.0)
    ok["uneven odds: p=0.5 at 2:1 -> f* = p - q/b = 0.25"] = abs(kelly_binary(0.5, 2.0) - 0.25) < 1e-12
    ok["continuous: mu 1%, sigma 20% -> f* = mu/sigma^2 = 0.25"] = abs(kelly_continuous(0.01, 0.2) - 0.25) < 1e-12
    g_star = growth_rate(f, 0.6, 1.0)
    ok["growth is maximized at Kelly (beats 0.5x and 1.5x)"] = (g_star > growth_rate(0.1, 0.6, 1.0)
                                                                and g_star > growth_rate(0.3, 0.6, 1.0))
    ok["2x Kelly drives growth to ~zero (overbetting is ruinous)"] = (abs(growth_rate(0.4, 0.6, 1.0)) < 0.005)
    ok["half Kelly keeps ~75% of the growth"] = (abs(growth_rate(0.1, 0.6, 1.0) / g_star - 0.75) < 0.03)
    ok["continuous Kelly = mu / sigma^2"] = (abs(kelly_continuous(0.001, 0.02) - 2.5) < 1e-12)
    bad = False
    try:
        kelly_binary(1.2, 1.0)
    except ValueError:
        bad = True
    ok["an impossible probability is rejected"] = bad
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
