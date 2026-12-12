"""ewma_vol - causal exponentially weighted volatility, on its own (backs the ewma-vol skill; split out of
triple-barrier and vol-targeting).

    from ewma_vol import ewma_vol, sizing_vol
    ewma_vol(returns, span=20)            # vol[t] uses returns up to and including t (known at t's close)
    sizing_vol(returns, span=20)          # vol[t] uses returns up to t-1: safe to size bar t's position with
    annualize(vol, periods_per_year=252)
    python ewma_vol.py --selftest

alpha = 2 / (span + 1). The first value is seeded with the first squared return. Mean is assumed 0 (standard for
returns over short horizons).
"""
from __future__ import annotations

import math
import random
import sys


def ewma_vol(returns, span=20):
    if span < 1:
        raise ValueError("span must be >= 1")
    a, var, out = 2 / (span + 1), None, []
    for r in returns:
        var = r * r if var is None else (1 - a) * var + a * r * r
        out.append(math.sqrt(var))
    return out


def sizing_vol(returns, span=20):
    """Lagged one bar: the value at t is what you knew BEFORE bar t's return. None at t = 0."""
    v = ewma_vol(returns, span)
    return [None] + v[:-1]


def annualize(vol, periods_per_year=252):
    return [None if v is None else v * math.sqrt(periods_per_year) for v in vol]


def _selftest() -> bool:
    ok = {}
    rng = random.Random("ewma_vol/selftest")
    ok["decay constant is 2/(span+1): span 3 halves the variance on a zero return"] = (
        abs(ewma_vol([0.01, 0.0], span=3)[1] - math.sqrt(0.5e-4)) < 1e-15)
    ok["span 1 is allowed (the boundary)"] = ewma_vol([0.02], span=1) == [0.02]
    ok["constant +-r returns give vol r"] = all(abs(v - 0.01) < 1e-15 for v in ewma_vol([0.01, -0.01] * 50))
    r = [rng.gauss(0, 0.01) for _ in range(500)] + [rng.gauss(0, 0.03) for _ in range(500)]
    v = ewma_vol(r, 30)
    ok["tracks a vol regime switch (1% -> 3%)"] = abs(v[480] - 0.01) < 0.004 and abs(v[999] - 0.03) < 0.01
    q = r[:600] + [x * 10 for x in r[600:]]
    ok["vol at t ignores everything after t"] = ewma_vol(q, 30)[599] == v[599]
    s = sizing_vol(r, 30)
    ok["sizing vol is the same series lagged one bar"] = s[0] is None and s[1:] == v[:-1]
    ok["annualizing scales by sqrt(periods)"] = abs(annualize([0.01])[0] - 0.01 * math.sqrt(252)) < 1e-15
    try:
        ewma_vol(r, 0)
        ok["planted bad input (span 0) is rejected"] = False
    except ValueError:
        ok["planted bad input (span 0) is rejected"] = True
    for k, val in ok.items():
        print(("PASS " if val else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
