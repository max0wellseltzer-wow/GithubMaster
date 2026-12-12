"""Effective number of independent series: N^2 / sum(c_ij^2) of their correlation matrix. Pure stdlib."""
from __future__ import annotations

import math
import random
import sys


def _corr(a: list[float], b: list[float]) -> float:
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    sab = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    saa = sum((x - ma) ** 2 for x in a)
    sbb = sum((y - mb) ** 2 for y in b)
    return sab / math.sqrt(saa * sbb) if saa > 0 and sbb > 0 else 0.0


def effective_trials(columns: list[list[float]]) -> float:
    cols = [c for c in columns if len(set(c)) > 1]
    n = len(cols)
    if n < 2:
        return float(n)
    s = 0.0
    for i in range(n):
        for j in range(n):
            s += 1.0 if i == j else _corr(cols[i], cols[j]) ** 2
    return n * n / s


def _selftest() -> int:
    rng = random.Random(0)
    ok = 0
    ind = [[rng.gauss(0, 1) for _ in range(3000)] for _ in range(6)]
    ok += 5.5 < effective_trials(ind) <= 6.0
    base = [rng.gauss(0, 1) for _ in range(3000)]
    ok += abs(effective_trials([base[:] for _ in range(6)]) - 1.0) < 1e-9
    two = [[x + rng.gauss(0, 0.01) for x in base] for _ in range(5)] + [[rng.gauss(0, 1) for _ in range(3000)]]
    ok += 1.33 < effective_trials(two) < 1.43       # eigenvalues ~5 and ~1: (5+1)^2 / (25+1) = 1.38, not 2
    ok += effective_trials([[1.0] * 10, [2.0] * 10]) == 0.0
    print(f"selftest {ok}/4")
    return 0 if ok == 4 else 1


if __name__ == "__main__":
    sys.exit(_selftest() if "--selftest" in sys.argv else print(__doc__) or 0)
