"""foxes.py: makers and fixers as rabbits and foxes (Deck idea 39, predator and prey).

When rabbits are many, foxes grow; when foxes are many, rabbits shrink; then the foxes starve. Drawn with rabbits across and
foxes up, such a pair goes round and round, always the same way (against the clock). So this counts the turning: each day is a
point (changes made, fixes made), both as logs, and the turn is the area swept around the middle. The same days dealt out in a
random order say how much turning is luck.

    python -B foxes.py               the turning, and how often shuffled days turn as much
    python -B foxes.py --selftest

A month and a half of days is few, and a turn found here would still not say that fixing feeds on making. Reads git only.
"""
from __future__ import annotations

import math
import random
import sys
from collections import Counter

from quakes import commits


def days() -> list[tuple[int, int]]:
    """(changes, fixes) of every day from the first to the last, quiet days too."""
    makes, fixes = Counter(), Counter()
    for t, fix, _ in commits():
        (fixes if fix else makes)[int(t // 24)] += 1
    every = makes.keys() | fixes.keys()
    return [(makes[d], fixes[d]) for d in range(min(every), max(every) + 1)]


def turning(points: list[tuple[int, int]]) -> float:
    """Twice the area swept round the middle, against the clock counted up."""
    logs = [(math.log1p(a), math.log1p(b)) for a, b in points]
    x0, y0 = (sum(p[i] for p in logs) / len(logs) for i in (0, 1))
    return sum((ax - x0) * (by - y0) - (bx - x0) * (ay - y0) for (ax, ay), (bx, by) in zip(logs, logs[1:]))


def report(draws: int = 4000) -> dict:
    points = days()
    dice, real = random.Random(39), turning(points)
    luck = sum(turning(dice.sample(points, len(points))) >= real for _ in range(draws)) / draws
    return {"days": points, "turn": real, "luck": luck}


def selftest() -> int:
    ring = [(round(20 + 15 * math.cos(a / 3)), round(20 + 15 * math.sin(a / 3))) for a in range(60)]
    assert turning(ring) > 0 > turning(ring[::-1]) and abs(turning([(1, 1), (5, 5), (2, 2)])) < 1e-9
    dice = random.Random(1)
    assert sum(turning(dice.sample(ring, 60)) >= turning(ring) for _ in range(200)) == 0
    print("FOXES OK")
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    if argv:
        print(__doc__)
        return 2
    got = report()
    print(f"{len(got['days'])} days; turning {got['turn']:+.2f}; shuffled days turn as much {got['luck']:.0%} of the time")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
