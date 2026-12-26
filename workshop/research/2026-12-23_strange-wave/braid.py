"""braid.py: the repo's parts plaited through time (braid words of rank crossings, the wacky catalogue no. 7).

Each part of GHM is a strand. Every day the strands stand in order of how much each was worked on over the last few days, and when
one overtakes another they cross. Written down, the crossings are a braid. If parts have their seasons, the leader keeps the
lead and the braid is loose; if every day is a new throw, it is a tangle. The same days in a random order say which.

    python -B braid.py               the order at each end, the crossings, and how many shuffled days make
    python -B braid.py --selftest

A tie keeps yesterday's order, so it makes no crossing. A crossing says one part passed another in commits and not why. Reads git only.
"""
from __future__ import annotations

import random
import sys
from collections import Counter

from quakes import commits

WINDOW, STRANDS = 3, 7


def part(path: str) -> str:
    bits = path.split("/")
    return "/".join(bits[:2]) if bits[0] in ("loadout", "workshop") and len(bits) > 2 else bits[0] if len(bits) > 1 else ""


def days() -> tuple[list[str], list[Counter]]:
    """(the busiest parts, one count of commits by part for each day worked)."""
    by: dict[int, Counter] = {}
    for t, _, files in commits():
        by.setdefault(int(t // 24), Counter()).update({part(f) for f in files} - {""})
    total = sum(by.values(), Counter())
    names = [n for n, _ in sorted(total.items(), key=lambda r: (-r[1], r[0]))[:STRANDS]]
    return names, [by[d] for d in sorted(by)]


def plait(names: list[str], every: list[Counter]) -> list[list[str]]:
    """The order of the strands on each day, the busiest first."""
    order, out = list(names), []
    for i in range(len(every)):
        near = sum(every[max(0, i - WINDOW + 1):i + 1], Counter())
        order = sorted(order, key=lambda n: -near[n])         # stable: a tie keeps the order it had
        out.append(order)
    return out


def crossings(orders: list[list[str]]) -> int:
    """Pairs that changed places from one day to the next."""
    return sum(b.index(x) > b.index(y) for a, b in zip(orders, orders[1:]) for i, x in enumerate(a) for y in a[i + 1:])


def report(draws: int = 1000) -> dict:
    names, every = days()
    orders, dice = plait(names, every), random.Random(7)
    luck = [crossings(plait(names, dice.sample(every, len(every)))) for _ in range(draws)]
    real = crossings(orders)
    return {"names": names, "orders": [[names.index(n) for n in o] for o in orders], "crossings": real, "shuffled": sum(luck) / draws,
            "luck": sum(n <= real for n in luck) / draws}


def selftest() -> int:
    assert part("loadout/kits/x/y.py") == "loadout/kits" and part("README.md") == "" and part("apps/a.py") == "apps"
    seasons = [Counter(a=5, b=1)] * 6 + [Counter(a=1, b=5)] * 6
    assert crossings(plait(["a", "b"], seasons)) == 1 and crossings(plait(["a", "b"], [Counter()] * 4)) == 0
    assert crossings([["a", "b", "c"], ["c", "b", "a"]]) == 3
    print("BRAID OK")
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    if argv:
        print(__doc__)
        return 2
    got = report()
    for at, title in ((0, "first day"), (-1, "last day")):
        print(f"{title}: " + ", ".join(got["names"][i] for i in got["orders"][at]))
    print(f"{got['crossings']} crossings in {len(got['orders'])} days; shuffled days make {got['shuffled']:.0f}, and as few {got['luck']:.1%} of the time")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
