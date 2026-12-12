"""half_life - radioactive decay as a time-weighting primitive (backs the half-life skill).

Fascination: radioactive decay. A quantity with a half-life loses half its value every fixed interval, forever
approaching but never reaching zero - the cleanest model of 'older means less'. It is the right primitive for
anything whose relevance fades with age: a trading edge's remaining strength, a cache's freshness, how much an
old data point should count, how much weight a stale vote deserves. Exact, closed-form, pure stdlib.

    from half_life import remaining, decay_weight, time_to_floor
    python half_life.py --selftest   # 6/6; one half-life halves the value; time-to-floor is exact
"""
from __future__ import annotations

import math
import sys


def decay_weight(age: float, half_life: float) -> float:
    """The multiplier for something of the given age: 1 at age 0, 0.5 at one half-life, 0.25 at two, ..."""
    if half_life <= 0:
        raise ValueError("half_life must be positive")
    return 0.5 ** (age / half_life)


def remaining(value: float, age: float, half_life: float) -> float:
    """How much of `value` remains after `age` has elapsed."""
    return value * decay_weight(age, half_life)


def time_to_floor(value: float, half_life: float, floor: float) -> float:
    """How long until `value` decays down to `floor` (0 if it is already at or below)."""
    if value <= floor:
        return 0.0
    if floor <= 0:
        return math.inf
    return half_life * math.log2(value / floor)


def weighted_mean(points, now: float, half_life: float):
    """A recency-weighted average of (time, value) points, weighting each by its decay from `now`."""
    num = den = 0.0
    for t, v in points:
        w = decay_weight(now - t, half_life)
        num += w * v
        den += w
    return num / den if den else 0.0


def _selftest() -> bool:
    ok = {}
    ok["age 0 keeps full value"] = (decay_weight(0, 10) == 1.0)
    ok["one half-life halves it"] = (abs(remaining(100, 10, 10) - 50.0) < 1e-9)
    ok["two half-lives quarter it"] = (abs(remaining(100, 20, 10) - 25.0) < 1e-9)
    ok["time to reach a quarter is two half-lives"] = (abs(time_to_floor(100, 10, 25) - 20.0) < 1e-9)
    ok["already-below-floor returns 0 time"] = (time_to_floor(10, 10, 20) == 0.0)
    # recency-weighted mean leans toward the newest point
    wm = weighted_mean([(0, 0.0), (10, 100.0)], now=10, half_life=10)   # old=0 weight .5, new=100 weight 1
    ok["recency-weighted mean leans to the newest point"] = (abs(wm - (0.5 * 0 + 1 * 100) / 1.5) < 1e-9)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("half_life is a library: from half_life import remaining, decay_weight, time_to_floor, weighted_mean")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
