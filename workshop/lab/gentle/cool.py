"""cool: the shortest round trip through 40 random towns, by trying random changes to the route.
Quench: keep a change only if it shortens the route. Slow cooling: early on, also keep some changes that make it
longer, less and less as it cools (simulated annealing). Every way gets the same number of tries.
What is counted: the length of the best route seen."""
from __future__ import annotations

import math
import random

KIND = "experiment (search)"
DIAL = "stride"
BET = ("With 40,000 tries, slow cooling ends on a shorter route than the quench. With 2,000 tries it does not: "
       "slowness needs room. A quench restarted 8 times lands between the two.")
MEANS = ("Locking in the first thing that looks better loses to settling slowly when there is room to settle. "
         "Starting over a few times recovers most of that loss, and needs no budget fixed ahead.")

TOWNS, HOT, COLD = 40, 0.2, 0.001


def best_route(far: list, tries: int, heat, rng: random.Random, starts: int = 1) -> float:
    """The shortest route seen in `tries` random two-edge swaps, shared over `starts` fresh starts.
    `heat(share of the tries done)` is how readily a longer route is kept; 0 keeps none."""
    count, best, each = len(far), math.inf, tries // starts
    for _ in range(starts):
        route = list(range(count))
        rng.shuffle(route)
        now = sum(far[route[i - 1]][route[i]] for i in range(count))
        best = min(best, now)
        for step in range(each):
            i, j = sorted(rng.sample(range(count), 2))
            if i == 0 and j == count - 1:
                continue                        # turning the whole route round changes nothing
            a, b, c, d = route[i - 1], route[i], route[j], route[(j + 1) % count]
            longer = far[a][c] + far[b][d] - far[a][b] - far[c][d]
            warm = heat(step / each)
            if longer < 0 or (warm > 0 and rng.random() < math.exp(-longer / warm)):
                route[i:j + 1] = route[i:j + 1][::-1]
                now += longer
                best = min(best, now)
    return best


def model(quick: bool = False) -> dict:
    rng = random.Random(4)
    ways = {"quench": (lambda done: 0.0, 1), "quench, 8 restarts": (lambda done: 0.0, 8),
            "slow cooling": (lambda done: HOT * (COLD / HOT) ** done, 1)}
    ends = {(name, tries): [] for name in ways for tries in (2000, 40000)}
    for _ in range(4 if quick else 12):
        towns = [(rng.random(), rng.random()) for _ in range(TOWNS)]
        far = [[math.dist(a, b) for b in towns] for a in towns]
        for (name, tries), lengths in ends.items():
            heat, starts = ways[name]
            lengths.append(best_route(far, tries, heat, rng, starts))
    mean = {key: sum(lengths) / len(lengths) for key, lengths in ends.items()}
    shorter = lambda other, tries: (f"{sum(slow < quick for slow, quick in zip(ends['slow cooling', tries], ends[other, tries]))} "  # noqa: E731
                                    f"of {len(ends[other, tries])} sets of towns")
    return {"urgent": mean["quench", 40000], "gentle": mean["slow cooling", 40000],
            "paired": True, "runs": (ends["quench", 40000], ends["slow cooling", 40000]), "unit": "route length after the same 40,000 tries",
            "price": "the tries are the same, but slow cooling must be told the number of tries before it starts (its "
                     "cooling is paced by it); a quench can be stopped at any time and keeps what it has",
            "edge": f"with only 2,000 tries: quench {mean['quench', 2000]:.3f}, slow cooling {mean['slow cooling', 2000]:.3f} "
                    f"(shorter on {shorter('quench', 2000)}). Against the fairer hurried way, a quench restarted 8 times, "
                    f"slow cooling at 40,000 tries was shorter on {shorter('quench, 8 restarts', 40000)}: not enough to call "
                    "(the exact test on those pairs, both directions: 0.098 on 2026-12-11)",
            "rows": [(f"{name}, {tries} tries", f"{mean[name, tries]:.3f}") for name, tries in ends]}
