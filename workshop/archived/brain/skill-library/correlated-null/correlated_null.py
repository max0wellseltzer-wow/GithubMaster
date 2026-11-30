"""Shuffle whole cross-sections of returns in time (correlation and distributions kept, time order destroyed), and
the Wilson interval of a gate's false-survivor rate. Pure stdlib."""
from __future__ import annotations

import math
import random
import sys


def shuffle_cross_sections(matrix: list[list[float | None]], seed: int = 0) -> list[list[float | None]]:
    """rows = time, columns = markets. Returns the rows in a random order; each market keeps its own listing pattern
    (a cell that was missing stays missing; a cell that was present but lands on a missing shuffled value is filled
    with one of that market's own returns at random)."""
    rng = random.Random(seed)
    order = list(range(len(matrix)))
    rng.shuffle(order)
    ncol = len(matrix[0]) if matrix else 0
    own = [[r[j] for r in matrix if r[j] is not None] for j in range(ncol)]
    out = []
    for t, src in enumerate(order):
        row = []
        for j in range(ncol):
            if matrix[t][j] is None:
                row.append(None)
            elif matrix[src][j] is not None:
                row.append(matrix[src][j])
            else:
                row.append(rng.choice(own[j]) if own[j] else 0.0)
        out.append(row)
    return out


def false_survivor_rate(passes: int, trials: int, z: float = 1.96) -> tuple[float, float, float]:
    if trials <= 0:
        return math.nan, math.nan, math.nan
    p = passes / trials
    c = (p + z * z / (2 * trials)) / (1 + z * z / trials)
    h = z * math.sqrt(p * (1 - p) / trials + z * z / (4 * trials * trials)) / (1 + z * z / trials)
    return p, max(0.0, c - h), min(1.0, c + h)


def _corr(a: list[float], b: list[float]) -> float:
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    sab = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    return sab / math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))


def _selftest() -> int:
    rng = random.Random(1)
    ok = 0
    f = [rng.gauss(0, 1) for _ in range(2000)]
    m = [[x + rng.gauss(0, 0.3), x + rng.gauss(0, 0.3)] for x in f]
    s = shuffle_cross_sections(m, 3)
    a, b = [r[0] for r in s], [r[1] for r in s]
    ok += abs(_corr(a, b) - _corr([r[0] for r in m], [r[1] for r in m])) < 1e-9          # correlation kept exactly
    trend = [[0.01 * (i % 50 < 25) + rng.gauss(0, 0.001)] for i in range(2000)]
    lag = lambda col: _corr(col[1:], col[:-1])  # noqa: E731
    ok += lag([r[0] for r in trend]) > 0.5 and abs(lag([r[0] for r in shuffle_cross_sections(trend, 4)])) < 0.1
    p, lo, hi = false_survivor_rate(35, 440)
    ok += abs(p - 0.0795) < 1e-3 and 0.05 < lo < p < hi < 0.11
    print(f"selftest {ok}/3")
    return 0 if ok == 3 else 1


if __name__ == "__main__":
    sys.exit(_selftest() if "--selftest" in sys.argv else print(__doc__) or 0)
